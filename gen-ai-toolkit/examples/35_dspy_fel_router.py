# -*- coding: utf-8 -*-
"""DSPy FEL Router: multi-level pipeline that routes then extracts.

Composes two DSPy modules into a pipeline that mirrors the FELFlow
architecture: first classify the query as single-layer (FEL1) or
two-layer (FEL2), then extract the appropriate structured output.

Workflow:
    1. Load layers and generate mixed FEL1/FEL2 examples via create_line_0()
    2. Route step: classify text as route=1 (single layer) or route=2 (two layers)
    3. Extract step: FEL1 (layer + WHERE) or FEL2 (two layers + spatial relation)
    4. Optimize both steps jointly with BootstrapFewShot
    5. Evaluate with a composite metric

Requires:
    pip install "gait[dspy]"
    ollama pull llama3.1:8b

Usage:
    export KB_PATH=~/Documents/ArcGIS/Projects/NorthSea
    python 35_dspy_fel_router.py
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

    # --- Build Literal type from layer names ---
    LayerName = Literal[tuple(layer_names)]  # type: ignore[valid-type]

    # --- Build schema description ---
    schema_lines = []
    for layer in layers:
        col_names = [c.name for c in layer.columns if c.dtype != "Geometry"]
        schema_lines.append(f"  {layer.name}: {', '.join(col_names)}")
    schema_desc = "\n".join(schema_lines)

    # --- Define signatures ---
    class RouteSignature(dspy.Signature):
        """Classify whether the query involves one layer (route=1) or two layers with a spatial relationship (route=2)."""

        text: str = dspy.InputField(
            desc="Natural language query about geospatial layers"
        )
        route: Literal[1, 2] = dspy.OutputField(
            desc="1 if the query involves a single layer, 2 if it involves two layers with a spatial relationship."
        )

    class FEL1Signature(dspy.Signature):
        f"""Extract a layer name and SQL WHERE clause from the input text.

Available layers and their columns:
{schema_desc}
"""

        text: str = dspy.InputField(
            desc="Natural language query about a single geospatial layer"
        )
        layer: LayerName = dspy.OutputField(desc="The layer name.")
        where: str = dspy.OutputField(
            desc="SQL WHERE clause for attribute filtering, or empty string."
        )

    class FEL2Signature(dspy.Signature):
        f"""Extract two layers, WHERE clauses, and spatial relationship from the text.

Available layers and their columns:
{schema_desc}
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
            desc="Distance value for withinDistance, or 0.0."
        )
        unit: str = dspy.OutputField(
            desc="Distance unit (meters, kilometers, feet, miles), or empty string."
        )

    # --- Composed pipeline module ---
    class FELRouter(dspy.Module):
        def __init__(self):
            self.router = dspy.ChainOfThought(RouteSignature)
            self.fel1 = dspy.ChainOfThought(FEL1Signature)
            self.fel2 = dspy.ChainOfThought(FEL2Signature)

        def forward(self, text: str):
            route_result = self.router(text=text)
            route = int(route_result.route)
            if route == 1:
                result = self.fel1(text=text)
                return dspy.Prediction(
                    route=1,
                    layer1=result.layer,
                    where1=result.where,
                    layer2="",
                    where2="",
                    relation="",
                    distance=0.0,
                    unit="",
                )
            else:
                result = self.fel2(text=text)
                return dspy.Prediction(
                    route=2,
                    layer1=result.layer1,
                    where1=result.where1,
                    layer2=result.layer2,
                    where2=result.where2,
                    relation=result.relation,
                    distance=float(result.distance),
                    unit=result.unit,
                )

    # --- Generate mixed FEL1/FEL2 examples ---
    random.seed(42)

    def make_example() -> dspy.Example:
        tm = fel.create_line_0()
        meta = tm.meta
        if hasattr(meta, "relation"):
            # FEL2
            return dspy.Example(
                text=tm.text,
                route=2,
                layer1=meta.layer1,
                where1=meta.where1,
                layer2=meta.layer2,
                where2=meta.where2,
                relation=meta.relation,
                distance=meta.distance,
                unit=meta.unit,
            ).with_inputs("text")
        else:
            # FEL1
            return dspy.Example(
                text=tm.text,
                route=1,
                layer1=meta.layer,
                where1=meta.where,
                layer2="",
                where2="",
                relation="",
                distance=0.0,
                unit="",
            ).with_inputs("text")

    trainset = [make_example() for _ in range(80)]
    devset = [make_example() for _ in range(20)]

    # --- Print distribution ---
    route_counts = {1: 0, 2: 0}
    for ex in trainset:
        route_counts[ex.route] += 1
    print(f"Training set: {route_counts[1]} FEL1, {route_counts[2]} FEL2")

    # --- Composite metric ---
    def metric(example, prediction, trace=None) -> float:
        score = 0.0
        total = 5.0

        # Route correct? (1 point)
        pred_route = int(prediction.route)
        if example.route != pred_route:
            return 0.0
        score += 1.0

        # Layer1 correct? (1 point)
        if example.layer1 == prediction.layer1:
            score += 1.0

        # WHERE1 semantically correct? (1 point)
        if _identical(example.where1, prediction.where1):
            score += 1.0

        if example.route == 2:
            # Layer2 correct? (1 point)
            if example.layer2 == prediction.layer2:
                score += 1.0
            # Relation correct? (1 point)
            if example.relation.lower() == prediction.relation.lower():
                score += 1.0
        else:
            # FEL1 — award remaining 2 points if above is correct
            score += 2.0

        return score / total

    # --- Evaluate baseline ---
    evaluate = Evaluate(
        devset=devset,
        metric=metric,
        num_threads=4,
        display_progress=True,
        display_table=5,
    )

    pipeline = FELRouter()
    print("\n=== Baseline ===")
    baseline_result = evaluate(pipeline)
    print(f"Baseline score: {baseline_result.score:.1f}%")

    # --- Optimize ---
    print("\n=== Optimizing with BootstrapFewShot ===")
    optimizer = dspy.BootstrapFewShot(
        metric=metric,
        max_bootstrapped_demos=8,
    )
    optimized = optimizer.compile(
        student=FELRouter(),
        trainset=trainset,
    )

    print("\n=== Optimized ===")
    optimized_result = evaluate(optimized)
    print(f"Optimized score: {optimized_result.score:.1f}%")
    print(f"Improvement: {optimized_result.score - baseline_result.score:+.1f}%")

    # --- Save ---
    out_path = "fel_router.json"
    optimized.save(out_path)
    print(f"\nSaved optimized module to {out_path}")

    # --- Test ---
    result = optimized(text="Show all wells with depth greater than 350 meters")
    print(f"\nTest 1: 'Show all wells with depth greater than 350 meters'")
    print(f"  route={result.route}, layer1={result.layer1}, where1={result.where1}")

    result = optimized(
        text="Find pipelines near wells that are within 500 meters"
    )
    print(f"\nTest 2: 'Find pipelines near wells that are within 500 meters'")
    print(
        f"  route={result.route}, layer1={result.layer1}, layer2={result.layer2}, "
        f"relation={result.relation}, distance={result.distance}, unit={result.unit}"
    )


if __name__ == "__main__":
    main()
