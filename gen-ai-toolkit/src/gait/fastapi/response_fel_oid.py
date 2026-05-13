"""Response model for FEL OID (Object ID) queries."""
from __future__ import annotations

from pydantic import Field

from .response_message import ResponseMessage


class ResponseFELOID(ResponseMessage):
    """Response model for FEL OID (Object ID) queries.

    :param layer_name: The name of the layer.
    :type layer_name: str | None
    :param layer_uri: The URI of the layer.
    :type layer_uri: str | None
    :param oid_field: The OID field name.
    :type oid_field: str | None
    :param oid_list: List of object IDs.
    :type oid_list: list[int]
    """
    layer_name: str | None = None
    layer_uri: str | None = None
    oid_field: str | None = None
    oid_list: list[int] = Field(default_factory=list)
