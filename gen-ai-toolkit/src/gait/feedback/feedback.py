from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class Feedback(BaseModel):
    """Feedback model for capturing user feedback on FEL queries and results."""

    feedback_id: str = Field(default_factory=lambda: str(uuid4()),
        description="Unique feedback identifier."
    )
    feedback_dt: datetime = Field(default_factory=lambda: datetime.now(timezone.utc),
        description="Feedback timestamp in UTC (Zulu time)."
    )
    kb_name: str = Field(...,
        description="Name of the knowledge base."
    )
    prompt: str = Field(...,
        description="Feedback prompt content."
    )
    response: dict[str, Any] = Field(default_factory=dict,
        description="Response from prompt."
    )
    feedback_comment: str | None = Field(default=None,
        description="Optional comment on the feedback."
    )
