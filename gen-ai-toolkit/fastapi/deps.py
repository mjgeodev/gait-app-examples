# -*- coding: utf-8 -*-
"""Centralized FastAPI dependencies for app-scoped resources.

Each function extracts a resource from ``request.app.state`` so that route
handlers can declare them via ``Depends(...)`` instead of reaching into
``request.app.state`` directly.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

from fastapi import Request

from gait import (
    DialogManager,
    Encoder,
    FeedbackManager,
    KBManager,
    TaskManager,
)


def get_logger(request: Request) -> logging.Logger:
    """Return the app-scoped logger."""
    return request.app.state.logger


def get_executor(request: Request) -> ThreadPoolExecutor:
    """Return the app-scoped thread-pool executor (for CPU-bound work)."""
    return request.app.state.executor


def get_task_manager(request: Request) -> TaskManager:
    """Return the app-scoped TaskManager."""
    return request.app.state.task_manager


def get_encoder(request: Request) -> Encoder:
    """Return the app-scoped Encoder."""
    return request.app.state.encoder


def get_feedback_manager(request: Request) -> FeedbackManager:
    """Return the app-scoped FeedbackManager."""
    return request.app.state.feedback_manager


def get_kb_manager(request: Request) -> KBManager:
    """Return the app-scoped KBManager."""
    return request.app.state.kb_manager


def get_dialog_manager(request: Request) -> DialogManager:
    """Return the app-scoped DialogManager."""
    return request.app.state.dialog_manager
