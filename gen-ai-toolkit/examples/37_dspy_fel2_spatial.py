# -*- coding: utf-8 -*-
"""DSPy FEL2 spatial relation extraction with multi-part metric.

Trains a DSPy ChainOfThought module to extract two layers, their WHERE
clauses, and the spatial relationship between them. Uses FEL2.same() for
full semantic comparison and a weighted partial-credit metric.

Workflow:
    1. Load layers and generate FEL2 examples via create_line_2()
    2. Define FEL2Signature with 7 output fields
    3. Score with weighted partial credit across all fields
    4. Optimize with BootstrapFewShot
    5. Evaluate with per-field accuracy breakdown

Requires:
    pip install "gait[dspy]"
    ollama pull llama3.1:8b

Usage:
    export KB_PATH=~/Documents/ArcGIS/Projects/NorthSea
    python 37_dspy_fel2_spatial.py
"""

import os
import random
from typing import Literal

import dspy
from dspy.evaluate import Evaluate

from gait import FEL, FEL2, Layers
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

    # --- Build Literal and schema ---
    LayerName = Literal[tuple(layer_names)]  # type: ignore[valid-type]

    schema_lines = []
    for layer in layers:
        col_names = [c.name for c in layer.columns if c.dtype != "Geometry"]
        schema_lines.append(f"  {layer.name}: {', '.join(col_names)}")
    schema_desc = "\n".join(schema_lines)

    # --- Define signature with 7 output fields ---
    class FEL2Signature(dspy.Signature):
        f"""Extract two layers, their SQL WHERE clauses, and the spatial relationship from the text.

Available layers and their columns:
{schema_desc}

Spatial relations: intersects, contains, within, withinDistance.
Use withinDistance when the text specifies a distance (e.g. "within 500 meters of").
"""

        text: str = dspy.InputField(
            desc="Natural language query about two geospatial layers with a spatial relationship"
        )
        layer1: LayerName = dspy.OutputField(desc="First layer name.")
        where1: str = dspy.OutputField(
            desc="SQL WHERE clause for first layer, or empty string."
        )
        layer2: LayerName = dspy.OutputField(desc="Second layer name.")
        where2: str = dspy.OutputField(
            desc="SQL WHERE clause for second layer, or empty string."
        )
        relation: str = dspy.OutputField(
            desc="Spatial relation: intersects, contains, within, or withinDistance."
        )
        distance: float = dspy.OutputField(
            desc="Distance value for withinDistance, or 0.0 if not applicable."
        )
        unit: str = dspy.OutputField(
            desc="Distance unit (meters, kilometers, feet, miles), or empty string."
        )

    # --- Generate FEL2 examples ---
    random.seed(42)

    def make_example() -> dspy.Example:
        tm = fel.create_line_2()
        meta = tm.meta
        return dspy.Example(
            text=tm.text,
            layer1=meta.layer1,
            where1=meta.where1,
            layer2=meta.layer2,
            where2=meta.where2,
            relation=meta.relation,
            distance=meta.distance,
            unit=meta.unit,
        ).with_inputs("text")

    trainset = [make_example() for _ in range(80)]
    devset = [make_example() for _ in range(20)]

    # --- Print samples ---
    print("\n=== Sample Training Examples ===")
    for ex in trainset[:3]:
        print(f"  text:     {ex.text}")
        print(f"  layer1:   {ex.layer1}, where1: {ex.where1}")
        print(f"  layer2:   {ex.layer2}, where2: {ex.where2}")
        print(f"  relation: {ex.relation}, distance: {ex.distance}, unit: {ex.unit}")
        print()

    # --- Weighted partial-credit metric ---
    def metric(example, prediction, trace=None) -> float:
        score = 0.0

        # Layers (0.3 each = 0.6 total)
        if prediction.layer1 in valid_layers and example.layer1 == prediction.layer1:
            score += 0.3
        if prediction.layer2 in valid_layers and example.layer2 == prediction.layer2:
            score += 0.3

        # WHERE clauses (0.15 each = 0.3 total) — sqlglot semantic comparison
        if _identical(example.where1, prediction.where1):
            score += 0.15
        if _identical(example.where2, prediction.where2):
            score += 0.15

        # Relation (0.1)
        if example.relation.lower() == prediction.relation.lower():
            score += 0.1

        return score

    # --- Evaluate baseline ---
    evaluate = Evaluate(
        devset=devset,
        metric=metric,
        num_threads=4,
        display_progress=True,
        display_table=5,
    )

    baseline_module = dspy.ChainOfThought(FEL2Signature)
    print("=== Baseline ===")
    baseline_result = evaluate(baseline_module)
    print(f"Baseline score: {baseline_result.score:.1f}%")

    # --- Optimize with BootstrapFewShot ---
    print("\n=== Optimizing with BootstrapFewShot ===")
    optimizer = dspy.BootstrapFewShot(
        metric=metric,
        max_bootstrapped_demos=8,
    )
    optimized = optimizer.compile(
        student=dspy.ChainOfThought(FEL2Signature),
        trainset=trainset,
    )

    print("\n=== Optimized ===")
    optimized_result = evaluate(optimized)
    print(f"Optimized score: {optimized_result.score:.1f}%")
    print(f"Improvement: {optimized_result.score - baseline_result.score:+.1f}%")

    # --- Per-field accuracy on devset ---
    print("\n=== Per-Field Accuracy (Optimized) ===")
    counts = {"layer1": 0, "layer2": 0, "where1": 0, "where2": 0, "relation": 0}
    for ex in devset:
        pred = optimized(text=ex.text)
        if ex.layer1 == pred.layer1:
            counts["layer1"] += 1
        if ex.layer2 == pred.layer2:
            counts["layer2"] += 1
        if _identical(ex.where1, pred.where1):
            counts["where1"] += 1
        if _identical(ex.where2, pred.where2):
            counts["where2"] += 1
        if ex.relation.lower() == pred.relation.lower():
            counts["relation"] += 1
    for field, correct in counts.items():
        print(f"  {field}: {correct}/{len(devset)} ({100 * correct / len(devset):.0f}%)")

    # --- Save ---
    out_path = "fel2_spatial.json"
    optimized.save(out_path)
    print(f"\nSaved optimized module to {out_path}")

    # --- Test ---
    result = optimized(
        text="Find pipelines near wells that are within 500 meters"
    )
    print(f"\nTest: 'Find pipelines near wells that are within 500 meters'")
    print(f"  layer1={result.layer1}, where1={result.where1}")
    print(f"  layer2={result.layer2}, where2={result.where2}")
    print(f"  relation={result.relation}, distance={result.distance}, unit={result.unit}")


if __name__ == "__main__":
    main()
