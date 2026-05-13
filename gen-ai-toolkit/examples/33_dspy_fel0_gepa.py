# -*- coding: utf-8 -*-
"""DSPy FEL0 extraction with GEPA optimizer and feedback-based metrics.

Trains a DSPy ChainOfThought module using the GEPA (Generalized Efficient
Prompt Adaptation) optimizer, which uses a reflection LM to learn from
prediction feedback and generate optimized instructions.

Workflow:
    1. Load layers and generate examples
    2. Define a feedback metric that returns score + explanation
    3. Configure GEPA with a reflection LM
    4. Compile and evaluate
    5. Inspect the optimized instructions

Requires:
    pip install "gait[dspy]"
    ollama pull llama3.1:8b
    ollama pull ministral-3:latest

Usage:
    export KB_PATH=~/Documents/ArcGIS/Projects/NorthSea
    python 33_dspy_fel0_gepa.py
"""

import os
import random
from typing import Literal

import dspy
from dspy import GEPA
from dspy.evaluate import Evaluate

from gait import FEL, Layers


def main():
    kb_path = os.path.expanduser(
        os.environ.get("KB_PATH", "~/Documents/ArcGIS/Projects/NorthSea")
    )

    # --- Configure base LM ---
    lm = dspy.LM(
        "ollama_chat/llama3.1:8b",
        api_base="http://localhost:11434",
        api_key="ollama",
        temperature=0.0,
        max_tokens=1024,
    )
    dspy.configure(lm=lm)

    # --- Reflection LM (can be a different/smaller model) ---
    reflection_lm = dspy.LM(
        "ollama_chat/ministral-3:latest",
        api_base="http://localhost:11434",
        api_key="ollama",
        temperature=0.0,
    )

    # --- Load layers ---
    layers = Layers.load(kb_path)
    fel = FEL(layers=layers)

    layer_names = [layer.name for layer in layers]
    valid_layers = set(layer_names)
    print(f"Layers: {layer_names}")

    # --- Build Literal type from layer names ---
    LayerName = Literal[tuple(layer_names)]  # type: ignore[valid-type]

    # --- Define signature with Literal-constrained outputs ---
    class FEL0Signature(dspy.Signature):
        """Extract layer1 and optional layer2 from the input text."""

        text: str = dspy.InputField(
            desc="Natural language query about geospatial layers"
        )
        layer1: LayerName = dspy.OutputField(desc="Primary layer name.")
        layer2: str = dspy.OutputField(
            desc="Secondary layer name, or empty string if only one layer."
        )

    # --- Generate examples with fixed seed ---
    random.seed(42)

    def make_example() -> dspy.Example:
        tm = fel.create_line_1().to_fel0()
        return dspy.Example(
            text=tm.text,
            layer1=tm.meta.layer1,
            layer2=tm.meta.layer2,
        ).with_inputs("text")

    trainset = [make_example() for _ in range(80)]
    valset = [make_example() for _ in range(20)]
    devset = [make_example() for _ in range(20)]

    # --- Feedback metric (GEPA requires 5 args: gold, pred, trace, pred_name, pred_trace) ---
    def metric_with_feedback(example, prediction, trace=None, pred_name=None, pred_trace=None):
        pred_l1 = prediction.layer1
        pred_l2 = prediction.layer2

        if pred_l1 not in valid_layers:
            return dspy.Prediction(
                score=0.0,
                feedback=f"layer1='{pred_l1}' is not a valid layer. Must be one of {layer_names}.",
            )

        if pred_l2 and pred_l2 not in valid_layers:
            return dspy.Prediction(
                score=0.0,
                feedback=f"layer2='{pred_l2}' is not a valid layer. Must be one of {layer_names} or empty.",
            )

        if example.layer1 == pred_l1 and example.layer2 == pred_l2:
            return dspy.Prediction(
                score=1.0,
                feedback=f"Correct: layer1='{pred_l1}', layer2='{pred_l2}'.",
            )

        if example.layer1 == pred_l1:
            return dspy.Prediction(
                score=0.5,
                feedback=f"layer1='{pred_l1}' is correct, but layer2 should be '{example.layer2}' not '{pred_l2}'.",
            )

        return dspy.Prediction(
            score=0.0,
            feedback=f"Incorrect: expected layer1='{example.layer1}', got '{pred_l1}'.",
        )

    # --- Evaluate baseline ---
    evaluate = Evaluate(
        devset=devset,
        metric=metric_with_feedback,
        num_threads=4,
        display_progress=True,
        display_table=5,
    )

    baseline = dspy.ChainOfThought(FEL0Signature)
    print("=== Baseline ===")
    baseline_result = evaluate(baseline)
    print(f"Baseline score: {baseline_result.score:.1f}%")

    # --- Optimize with GEPA ---
    print("\n=== Optimizing with GEPA ===")
    optimizer = GEPA(
        metric=metric_with_feedback,
        auto="medium",
        num_threads=4,
        track_stats=True,
        reflection_minibatch_size=3,
        reflection_lm=reflection_lm,
    )
    optimized = optimizer.compile(
        dspy.ChainOfThought(FEL0Signature),
        trainset=trainset,
        valset=valset,
    )

    print("\n=== Optimized ===")
    optimized_result = evaluate(optimized)
    print(f"Optimized score: {optimized_result.score:.1f}%")
    print(f"Improvement: {optimized_result.score - baseline_result.score:+.1f}%")

    # --- Inspect optimized instructions ---
    print("\n=== Optimized Instructions ===")
    for name, param in optimized.named_parameters():
        if hasattr(param, "signature"):
            print(f"{name}: {param.signature.instructions}")

    # --- Save ---
    out_path = "fel0_gepa.json"
    optimized.save(out_path)
    print(f"\nSaved optimized module to {out_path}")


if __name__ == "__main__":
    main()
