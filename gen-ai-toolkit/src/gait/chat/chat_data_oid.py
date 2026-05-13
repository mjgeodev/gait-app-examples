from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChatDataOID(BaseModel):
    """Object ID list response data.

    :var type: Discriminator field, always "oid"
    :var oids: List of OIDs
    """

    type: Literal["oid"] = "oid"
    oids: list[int] = Field(default_factory=list, description="List of OIDs")
