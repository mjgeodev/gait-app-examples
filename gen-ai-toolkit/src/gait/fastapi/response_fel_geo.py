"""Response model for FEL Geo queries."""
from __future__ import annotations

from typing import Any

from pydantic import Field

from .response_message import ResponseMessage


class ResponseFELGeo(ResponseMessage):
    """Response model for geographic data queries.

    Extends ResponseMessage with geographic-specific fields including
    layer information and GeoJSON representation of spatial data.

    :param layer_name: Optional name of the layer
    :type layer_name: str | None
    :param layer_uri: Optional URI of the layer
    :type layer_uri: str | None
    :param geo_json: GeoJSON representation of the geographic data
    :type geo_json: dict[str, Any]
    """
    layer_name: str | None = None
    layer_uri: str | None = None
    geo_json: dict[str, Any] = Field(default_factory=dict)
