# -*- coding: utf-8 -*-
"""Task status and info models."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class TaskStatus(str, Enum):
    """Task execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskInfo(BaseModel):
    """Information about a background task."""
    task_id: str
    status: TaskStatus
    message: str
    started_at: datetime
    completed_at: datetime | None = None
    error: str | None = None
