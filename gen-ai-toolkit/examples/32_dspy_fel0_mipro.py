# -*- coding: utf-8 -*-
"""DSPy FEL0 extraction with MIPROv2 optimizer and partial-credit metrics.

Trains a DSPy ChainOfThought module to extract layer1/layer2 from natural
language queries using the MIPROv2 optimizer. Uses Literal types for layer
constraints and dspy.Refine for output validation with automatic retries.

Workflow:
    1. Load geospatial layers and generate 80/20/20 train/val/dev splits
    2. Define FEL0Signature with Literal-constrained outputs
    3. Wrap module with dspy.Refine for auto-retry on invalid outputs
    4. Score with partial credit (correct layer1 = 0.5, both = 1.0)
    5. Optimize with MIPROv2 (auto="medium")
    6. Evaluate and save

Requires:
    pip install "gait[dspy]"
    ollama pull llama3.1:8b

Usage:
    export KB_PATH=~/Documents/ArcGIS/Projects/NorthSea
    python 32_dspy_fel0_mipro.py
"""

import os
import random
from typing import Literal

import dspy
from dspy.evaluate import Evaluate

from gait import FEL, Layers


def main():
    kb_path = os.path.expanduser(
        os.environ.get("KB_PATH", "~/Documents/ArcGIS/Projects/NorthSea")
    )

    # --- Configure LM ---
    lm = dspy.LM(
        "ollama_chat/llama3.1:8b",
        api_base="http://localhost:11434",
        api_key="ollama",
        temperature=0.0,
        max_tokens=1024,
    )
    dspy.configure(lm=lm)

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

    # --- Reward function for Refine ---
    def valid_layers_reward(args, pred) -> float:
        if pred.layer1 not in valid_layers:
            return 0.0
        if pred.layer2 and pred.layer2 not in valid_layers:
            return 0.0
        return 1.0

    # --- Wrap ChainOfThought with Refine for auto-retry ---
    module = dspy.Refine(
        module=dspy.ChainOfThought(FEL0Signature),
        N=3,
        reward_fn=valid_layers_reward,
        threshold=1.0,
    )

    # --- Partial-credit metric ---
    def metric(example, prediction, trace=None) -> float:
        if prediction.layer1 not in valid_layers:
            return 0.0
        if prediction.layer2 and prediction.layer2 not in valid_layers:
            return 0.0
        if (
            example.layer1 == prediction.layer1
            and example.layer2 == prediction.layer2
        ):
            return 1.0
        if example.layer1 == prediction.layer1:
            return 0.5
        return 0.0

    # --- Evaluate baseline ---
    evaluate = Evaluate(
        devset=devset,
        metric=metric,
        num_threads=4,
        display_progress=True,
        display_table=5,
    )

    print("=== Baseline ===")
    baseline_result = evaluate(module)
    print(f"Baseline score: {baseline_result.score:.1f}%")

    # --- Optimize with MIPROv2 ---
    print("\n=== Optimizing with MIPROv2 ===")
    optimizer = dspy.MIPROv2(metric=metric, auto="medium")
    optimized = optimizer.compile(
        module,
        trainset=trainset,
        valset=valset,
        max_bootstrapped_demos=4,
        minibatch=False,
    )

    print("\n=== Optimized ===")
    optimized_result = evaluate(optimized)
    print(f"Optimized score: {optimized_result.score:.1f}%")
    print(f"Improvement: {optimized_result.score - baseline_result.score:+.1f}%")

    # --- Save ---
    out_path = "fel0_mipro.json"
    optimized.save(out_path)
    print(f"\nSaved optimized module to {out_path}")

    # --- Test ---
    result = optimized(text="Find pipelines near wells within 500 meters")
    print(f"\nTest: 'Find pipelines near wells within 500 meters'")
    print(f"Result: layer1={result.layer1}, layer2={result.layer2}")


if __name__ == "__main__":
    main()
