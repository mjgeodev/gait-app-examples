# -*- coding: utf-8 -*-
"""FastAPI dependency for resolving KB name to a KBEntry."""

from __future__ import annotations

from fastapi import HTTPException, Request, status

from gait import KBEntry, KBManager


def get_kb_entry(
        kb_name: str,
        request: Request,
) -> KBEntry:
    """FastAPI dependency: resolve ``kb_name`` path parameter to a :class:`KBEntry`.

    :param kb_name: KB name from URL path.
    :param request: The HTTP request (provides access to app.state).
    """
    manager: KBManager = request.app.state.kb_manager
    try:
        return manager.get_entry(kb_name)
    except KeyError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e).strip('"'),
        ) from e
