# -*- coding: utf-8 -*-
"""DSPy FEL0 extraction with BootstrapFewShot optimizer.

Trains a DSPy module to extract layer1/layer2 from natural language
queries using BootstrapFewShot. Uses Literal types to constrain
layer names and a dspy.Module subclass for composability.

Workflow:
    1. Load geospatial layers from a KBase path
    2. Generate training/validation examples via the FEL system
    3. Define a FEL0Signature with Literal-constrained outputs
    4. Evaluate baseline accuracy
    5. Optimize with BootstrapFewShot
    6. Save and reload the optimized module

Requires:
    pip install "gait[dspy]"
    ollama pull llama3.1:8b

Usage:
    export KB_PATH=~/Documents/ArcGIS/Projects/NorthSea
    python 31_dspy_fel0_bootstrap.py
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

    # --- Load layers and create FEL generator ---
    layers = Layers.load(kb_path)
    fel = FEL(layers=layers)

    layer_names = [layer.name for layer in layers]
    print(f"Layers: {layer_names}")

    # --- Build Literal type from layer names ---
    LayerName = Literal[tuple(layer_names)]  # type: ignore[valid-type]

    # --- Define signature with Literal-constrained outputs ---
    class FEL0Signature(dspy.Signature):
        """Given a text about spatial layer queries, extract layer1 and optional layer2."""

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

    # --- Define composable module ---
    class FEL0Extractor(dspy.Module):
        def __init__(self):
            self.predict = dspy.ChainOfThought(FEL0Signature)

        def forward(self, text: str):
            return self.predict(text=text)

    # --- Metric ---
    def metric(example, prediction, trace=None) -> bool:
        return (
            example.layer1 == prediction.layer1
            and example.layer2 == prediction.layer2
        )

    # --- Baseline evaluation ---
    evaluate = Evaluate(
        devset=devset,
        metric=metric,
        num_threads=4,
        display_progress=True,
        display_table=5,
    )

    student = FEL0Extractor()
    print("\n=== Baseline ===")
    baseline_result = evaluate(student)
    print(f"Baseline score: {baseline_result.score:.1f}%")

    # --- Optimize with BootstrapFewShot ---
    print("\n=== Optimizing with BootstrapFewShot ===")
    optimizer = dspy.BootstrapFewShot(
        metric=metric,
        max_bootstrapped_demos=16,
    )
    optimized = optimizer.compile(student=student, trainset=trainset)

    print("\n=== Optimized ===")
    optimized_result = evaluate(optimized)
    print(f"Optimized score: {optimized_result.score:.1f}%")
    print(f"Improvement: {optimized_result.score - baseline_result.score:+.1f}%")

    # --- Save and reload ---
    out_path = "fel0_bootstrap.json"
    optimized.save(out_path)
    print(f"\nSaved optimized module to {out_path}")

    # Reload and test
    reloaded = FEL0Extractor()
    reloaded.load(out_path)
    result = reloaded(text="Show all wells with depth greater than 350 meters")
    print(f"\nTest: 'Show all wells with depth greater than 350 meters'")
    print(f"Result: layer1={result.layer1}, layer2={result.layer2}")


if __name__ == "__main__":
    main()
