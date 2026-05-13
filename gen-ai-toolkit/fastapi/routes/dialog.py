# -*- coding: utf-8 -*-
"""Dialog management endpoints (session-scoped, not KB-scoped)."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from gait import Dialog, DialogManager, ResponseMessage
from auth import verify_arcgis_token
from deps import get_dialog_manager, get_logger
from session import get_dialog, get_session_id

router = APIRouter(tags=["Dialog"])


@router.get(
    "/dialog",
    description="Get the dialog history for a specific session",
    summary="Get the dialog history for a specific session",
    operation_id="get_dialog",
)
async def get_dialog_history(
    request: Request,
    token: str = Depends(verify_arcgis_token),
) -> list[dict[str, str] | BaseModel]:
    dialog = get_dialog(request)
    return list(dialog)


@router.delete(
    "/dialog",
    description="Clear dialog history for a specific session",
    summary="Clear dialog history for a specific session",
    operation_id="delete_dialog",
    response_model=ResponseMessage,
)
async def delete_dialog(
    request: Request,
    dialog_manager: DialogManager = Depends(get_dialog_manager),
    logger: logging.Logger = Depends(get_logger),
    token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    session_id = get_session_id(request)
    try:
        new_dialog = Dialog.instance()
        dialog_manager.set_dialog(session_id, new_dialog)
        return ResponseMessage(
            message=f"Dialog cleared successfully for session: {session_id}",
        )
    except Exception as e:
        logger.error(f"Failed to clear dialog for session {session_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )
