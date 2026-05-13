from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from .chat_data_field_definition import FieldDefinition


class ChatDataRecordSet(BaseModel):
    """ArcGIS RecordSet response data.

    Generic response type for any agent that returns tabular records in ArcGIS RecordSet format.
    Similar to FeatureSet but for non-spatial data (no geometry).

    :var type: Discriminator field, always "recordset"
    :var fields: Array of field definitions
    :var records: List of records with attribute values
    """

    type: Literal["recordset"] = "recordset"
    fields: list[FieldDefinition] = Field(
        default_factory=list,
        description="Array of field definitions",
    )
    records: list[dict[str, Any]] = Field(
        default_factory=list,
        description="List of records in ArcGIS RecordSet format",
    )
