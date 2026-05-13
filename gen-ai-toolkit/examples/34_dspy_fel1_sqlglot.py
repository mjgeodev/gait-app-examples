# -*- coding: utf-8 -*-
"""DSPy FEL1 extraction with sqlglot-based semantic WHERE clause comparison.

Trains a DSPy ChainOfThought module to extract a layer name and SQL WHERE
clause from natural language queries. Uses sqlglot to normalize and compare
WHERE clauses semantically, so 'x > 5 AND y = 1' matches 'y = 1 AND x > 5'.

Workflow:
    1. Load geospatial layers and their column schemas
    2. Generate FEL1 examples (text -> layer + WHERE clause)
    3. Define a metric using sqlglot semantic equivalence
    4. Evaluate baseline, optimize with BootstrapFewShot
    5. Compare baseline vs optimized scores

Requires:
    pip install "gait[dspy]"
    ollama pull llama3.1:8b

Usage:
    export KB_PATH=~/Documents/ArcGIS/Projects/NorthSea
    python 34_dspy_fel1_sqlglot.py
"""

import os
import random
from typing import Literal

import dspy
from dspy.evaluate import Evaluate

from gait import FEL, Layers
from gait.fel.fel_base import _identical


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

    # --- Build schema description for the signature ---
    schema_lines = []
    for layer in layers:
        col_names = [c.name for c in layer.columns if c.dtype != "Geometry"]
        schema_lines.append(f"  {layer.name}: {', '.join(col_names)}")
    schema_desc = "\n".join(schema_lines)
    print(f"Schema:\n{schema_desc}")

    # --- Build Literal type from layer names ---
    LayerName = Literal[tuple(layer_names)]  # type: ignore[valid-type]

    # --- Define signature ---
    class FEL1Signature(dspy.Signature):
        f"""Extract a layer name and SQL WHERE clause from the input text.

Available layers and their columns:
{schema_desc}
"""

        text: str = dspy.InputField(
            desc="Natural language query about geospatial layers with attribute filters"
        )
        layer: LayerName = dspy.OutputField(desc="The layer name.")
        where: str = dspy.OutputField(
            desc="SQL WHERE clause for attribute filtering, or empty string if no filter."
        )

    # --- Generate examples with fixed seed ---
    random.seed(42)

    def make_example() -> dspy.Example:
        tm = fel.create_line_1()
        return dspy.Example(
            text=tm.text,
            layer=tm.meta.layer,
            where=tm.meta.where,
        ).with_inputs("text")

    trainset = [make_example() for _ in range(80)]
    valset = [make_example() for _ in range(20)]
    devset = [make_example() for _ in range(20)]

    # --- Print a few examples ---
    print("\n=== Sample Training Examples ===")
    for ex in trainset[:3]:
        print(f"  text:  {ex.text}")
        print(f"  layer: {ex.layer}")
        print(f"  where: {ex.where}")
        print()

    # --- Metric using sqlglot semantic equivalence ---
    def metric(example, prediction, trace=None) -> float:
        # Invalid layer name
        if prediction.layer not in valid_layers:
            return 0.0
        # Wrong layer
        if example.layer != prediction.layer:
            return 0.0
        # Correct layer + semantically equivalent WHERE clause
        if _identical(example.where, prediction.where):
            return 1.0
        # Correct layer but wrong WHERE
        return 0.5

    # --- Evaluate baseline ---
    evaluate = Evaluate(
        devset=devset,
        metric=metric,
        num_threads=4,
        display_progress=True,
        display_table=5,
    )

    baseline = dspy.ChainOfThought(FEL1Signature)
    print("=== Baseline ===")
    baseline_result = evaluate(baseline)
    print(f"Baseline score: {baseline_result.score:.1f}%")

    # --- Optimize with BootstrapFewShot ---
    print("\n=== Optimizing with BootstrapFewShot ===")
    optimizer = dspy.BootstrapFewShot(
        metric=metric,
        max_bootstrapped_demos=16,
    )
    optimized = optimizer.compile(
        student=dspy.ChainOfThought(FEL1Signature),
        trainset=trainset,
    )

    print("\n=== Optimized ===")
    optimized_result = evaluate(optimized)
    print(f"Optimized score: {optimized_result.score:.1f}%")
    print(f"Improvement: {optimized_result.score - baseline_result.score:+.1f}%")

    # --- Save ---
    out_path = "fel1_sqlglot.json"
    optimized.save(out_path)
    print(f"\nSaved optimized module to {out_path}")

    # --- Test ---
    result = optimized(text="Show all wells with depth greater than 350 meters")
    print(f"\nTest: 'Show all wells with depth greater than 350 meters'")
    print(f"Result: layer={result.layer}, where={result.where}")


if __name__ == "__main__":
    main()
