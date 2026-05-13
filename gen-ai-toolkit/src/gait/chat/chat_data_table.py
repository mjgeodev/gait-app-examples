from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatDataTable(BaseModel):
    """Table response data.

    :var type: Discriminator field, always "table"
    :var head: The table header
    :var body: The table body
    """

    type: Literal["table"] = "table"
    head: list[str] = Field(default_factory=list, description="The table header")
    body: list[list[Any]] = Field(default_factory=list, description="The table body")
