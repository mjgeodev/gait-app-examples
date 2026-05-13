from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChatDataFEL(BaseModel):
    """Find Existing Location query parameters.

    :var type: Discriminator field, always "fel"
    :var layer1: The first entity or layer identified in the query.
    :var where1: SQL-like WHERE clause for filtering the first entity.
    :var layer2: The second entity or layer for spatial relationships.
    :var where2: SQL-like WHERE clause for filtering the second entity.
    :var relation: Spatial relationship between the two layers (e.g., 'within', 'intersects').
    :var distance: Distance value for spatial proximity queries.
    :var unit: Unit of measurement for the distance (e.g., 'meters', 'feet', 'miles').
    """

    type: Literal["fel"] = "fel"

    layer1: str | None = Field(
        default=None,
        description="The first entity or layer.",
    )

    where1: str | None = Field(
        default=None,
        description="An optional SQL like expression to perform attribute filtering on the first entity.",
    )

    layer2: str | None = Field(
        default=None,
        description="The second entity or layer to relate to.",
    )

    where2: str | None = Field(
        default=None,
        description="An optional SQL like expression to perform attribute filtering on the second entity.",
    )

    relation: str | None = Field(
        default=None,
        description="The spatial relation between the entities.",
    )

    distance: float | None = Field(
        default=None,
        description="Optional spatial distance value.",
    )

    unit: str | None = Field(
        default=None,
        description="Optional spatial distance unit like 'meters', 'feet'.",
    )
