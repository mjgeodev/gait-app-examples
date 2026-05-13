# -*- coding: utf-8 -*-
"""Session and dialog management utilities."""

import uuid

from fastapi import Request

from gait import Dialog


def get_session_id(request: Request) -> str:
    """Get session ID from the HTTP request.

    Checks session cookie first, then X-Session-Id header,
    then generates a new UUID.

    :param request: The HTTP request.
    :return: The session ID string.
    """
    session_id = request.session.get("session_id")
    if not session_id:
        session_id = request.headers.get("X-Session-Id")
        if not session_id:
            session_id = str(uuid.uuid4())
        request.session["session_id"] = session_id
    return session_id


def get_dialog(request: Request) -> Dialog:
    """Get or create a Dialog instance for the current user session.

    :param request: The FastAPI request object containing session information.
    :return: A Dialog instance for maintaining conversation state.
    """
    session_id = get_session_id(request)
    return request.app.state.dialog_manager.get_dialog(session_id)
