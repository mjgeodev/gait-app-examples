from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from .chat_data_field_definition import FieldDefinition


class ChatDataFeatureSet(BaseModel):
    """ArcGIS FeatureSet response data.

    Generic response type for any agent that returns geographic features
    in ArcGIS FeatureSet format. Can be used for geocoding, spatial queries,
    buffers, sketches, or any geospatial operation results.

    :var type: Discriminator field, always "featureset"
    :var geometryType: The geometry type of features (e.g., esriGeometryPoint)
    :var spatialReference: Spatial reference object with wkid
    :var hasZ: Whether geometries include Z values (elevation)
    :var hasM: Whether geometries include M values (measures)
    :var fields: Array of field definitions
    :var features: List of features in ArcGIS FeatureSet format
    :var exceededTransferLimit: Whether the result set was truncated
    :var objectIdFieldName: Name of the object ID field
    :var globalIdFieldName: Name of the global ID field
    :var displayFieldName: Name of the primary display field
    """

    type: Literal["featureset"] = "featureset"
    geometryType: str = Field(
        description="Geometry type (esriGeometryPoint, esriGeometryPolyline, esriGeometryPolygon, etc.)",
    )
    spatialReference: dict[str, Any] | None = Field(
        default=None,
        description="Spatial reference object (e.g., {'wkid': 4326})",
    )
    hasZ: bool | None = Field(
        default=None,
        description="Indicates if geometries have Z values (elevation)",
    )
    hasM: bool | None = Field(
        default=None,
        description="Indicates if geometries have M values (measures)",
    )
    fields: list[FieldDefinition] = Field(
        default_factory=list,
        description="Array of field definitions",
    )
    features: list[dict[str, Any]] = Field(
        default_factory=list,
        description="List of features in ArcGIS FeatureSet format with geometry {x, y, spatialReference} and attributes",
    )
    exceededTransferLimit: bool | None = Field(
        default=None,
        description="Indicates whether the result set was truncated due to transfer limits",
    )
    objectIdFieldName: str | None = Field(
        default=None,
        description="Name of the object ID field",
    )
    globalIdFieldName: str | None = Field(
        default=None,
        description="Name of the global ID field",
    )
    displayFieldName: str | None = Field(
        default=None,
        description="Name of the primary display field",
    )
