# -*- coding: utf-8 -*-
"""DSPy prompt distillation: optimize on a larger model, deploy on a smaller one.

Demonstrates cross-model prompt transfer by optimizing FEL0 extraction
with a larger model (llama3.1:8b), then evaluating whether the learned
prompts and demonstrations improve a smaller model (ministral-3).

Workflow:
    1. Define FEL0 signature with Literal-constrained layer names
    2. Evaluate baseline on both large and small models
    3. Optimize with BootstrapFewShot using the large model
    4. Evaluate the optimized module on the large model
    5. Transfer: evaluate the same optimized module on the small model
    6. Compare all scores to measure prompt portability

Requires:
    pip install "gait[dspy]"
    ollama pull llama3.1:8b
    ollama pull ministral-3:latest

Usage:
    export KB_PATH=~/Documents/ArcGIS/Projects/NorthSea
    python 38_dspy_prompt_distillation.py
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

    # --- Configure models ---
    large_lm = dspy.LM(
        "ollama_chat/llama3.1:8b",
        api_base="http://localhost:11434",
        api_key="ollama",
        temperature=0.0,
        max_tokens=1024,
    )
    small_lm = dspy.LM(
        "ollama_chat/ministral-3:latest",
        api_base="http://localhost:11434",
        api_key="ollama",
        temperature=0.0,
        max_tokens=1024,
    )

    # --- Load layers ---
    layers = Layers.load(kb_path)
    fel = FEL(layers=layers)

    layer_names = [layer.name for layer in layers]
    valid_layers = set(layer_names)
    print(f"Layers: {layer_names}")

    # --- Build Literal type ---
    LayerName = Literal[tuple(layer_names)]  # type: ignore[valid-type]

    # --- Define signature ---
    class FEL0Signature(dspy.Signature):
        """Extract layer1 and optional layer2 from the input text."""

        text: str = dspy.InputField(
            desc="Natural language query about geospatial layers"
        )
        layer1: LayerName = dspy.OutputField(desc="Primary layer name.")
        layer2: str = dspy.OutputField(
            desc="Secondary layer name, or empty string if only one layer."
        )

    # --- Generate examples ---
    random.seed(42)

    def make_example() -> dspy.Example:
        tm = fel.create_line_1().to_fel0()
        return dspy.Example(
            text=tm.text,
            layer1=tm.meta.layer1,
            layer2=tm.meta.layer2,
        ).with_inputs("text")

    trainset = [make_example() for _ in range(80)]
    devset = [make_example() for _ in range(20)]

    # --- Metric ---
    def metric(example, prediction, trace=None) -> bool:
        return (
            example.layer1 == prediction.layer1
            and example.layer2 == prediction.layer2
        )

    evaluate = Evaluate(
        devset=devset,
        metric=metric,
        num_threads=4,
        display_progress=True,
        display_table=0,
    )

    # --- Step 1: Baseline on large model ---
    print("=" * 60)
    print("Step 1: Baseline on large model (llama3.1:8b)")
    print("=" * 60)
    dspy.configure(lm=large_lm)
    large_baseline = dspy.ChainOfThought(FEL0Signature)
    large_baseline_result = evaluate(large_baseline)
    print(f"Large model baseline: {large_baseline_result.score:.1f}%")

    # --- Step 2: Baseline on small model ---
    print("\n" + "=" * 60)
    print("Step 2: Baseline on small model (ministral-3)")
    print("=" * 60)
    dspy.configure(lm=small_lm)
    small_baseline = dspy.ChainOfThought(FEL0Signature)
    small_baseline_result = evaluate(small_baseline)
    print(f"Small model baseline: {small_baseline_result.score:.1f}%")

    # --- Step 3: Optimize on large model ---
    print("\n" + "=" * 60)
    print("Step 3: Optimize with BootstrapFewShot on large model")
    print("=" * 60)
    dspy.configure(lm=large_lm)
    optimizer = dspy.BootstrapFewShot(
        metric=metric,
        max_bootstrapped_demos=16,
    )
    optimized = optimizer.compile(
        student=dspy.ChainOfThought(FEL0Signature),
        trainset=trainset,
    )

    # --- Step 4: Evaluate optimized on large model ---
    print("\n" + "=" * 60)
    print("Step 4: Optimized module on large model")
    print("=" * 60)
    large_optimized_result = evaluate(optimized)
    print(f"Large model optimized: {large_optimized_result.score:.1f}%")

    # --- Step 5: Transfer — evaluate optimized on small model ---
    print("\n" + "=" * 60)
    print("Step 5: Transfer optimized prompts to small model")
    print("=" * 60)
    dspy.configure(lm=small_lm)
    small_optimized_result = evaluate(optimized)
    print(f"Small model with optimized prompts: {small_optimized_result.score:.1f}%")

    # --- Step 6: Inspect what was learned ---
    print("\n" + "=" * 60)
    print("Optimized Instructions")
    print("=" * 60)
    for name, param in optimized.named_parameters():
        if hasattr(param, "signature"):
            print(f"  {name}: {param.signature.instructions}")
        if hasattr(param, "demos") and param.demos:
            print(f"  {name}: {len(param.demos)} few-shot demos")

    # --- Summary ---
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"  Large model baseline:          {large_baseline_result.score:.1f}%")
    print(f"  Large model optimized:         {large_optimized_result.score:.1f}%")
    print(f"  Small model baseline:          {small_baseline_result.score:.1f}%")
    print(f"  Small model with distillation: {small_optimized_result.score:.1f}%")
    print(
        f"  Distillation gain (small):     "
        f"{small_optimized_result.score - small_baseline_result.score:+.1f}%"
    )

    # --- Save ---
    out_path = "fel0_distilled.json"
    optimized.save(out_path)
    print(f"\nSaved optimized module to {out_path}")


if __name__ == "__main__":
    main()
