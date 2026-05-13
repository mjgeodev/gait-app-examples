# -*- coding: utf-8 -*-
"""KBase registry CRUD endpoints."""

from __future__ import annotations

import asyncio
from html import escape as html_escape
import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status

from gait import KBEntry, KBManager, KBModel, ResponseMessage
from auth import verify_arcgis_token
from deps import get_kb_manager

router = APIRouter(tags=["KBase"])


@router.get(
    "/kbase",
    description="List all registered knowledge bases",
    summary="List all registered knowledge bases",
    operation_id="get_kbase",
)
async def get_kbase(
        manager: KBManager = Depends(get_kb_manager),
        token: str = Depends(verify_arcgis_token),
) -> list[KBModel]:
    return list(manager)


@router.put(
    "/kbase",
    description="Add or update a knowledge base entry",
    summary="Add or update a knowledge base entry",
    operation_id="put_kbase",
    response_model=ResponseMessage,
)
async def put_kbase(
        body: KBModel,
        manager: KBManager = Depends(get_kb_manager),
        token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    # Normalize the path and reject any ".." traversal components.
    expanded = os.path.expanduser(body.kb_path)
    normalized = os.path.normpath(expanded)
    if ".." in Path(normalized).parts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="kb_path must not contain '..' path components.",
        )
    manager += KBEntry(kb_name=body.kb_name, kb_path=normalized)
    await asyncio.to_thread(manager.dump)
    return ResponseMessage(message=f"Added KB entry '{body.kb_name}'")


@router.delete(
    "/kbase/{kb_name}",
    description="Remove a knowledge base entry by name",
    summary="Remove a knowledge base entry by name",
    operation_id="delete_kbase",
    response_model=ResponseMessage,
)
async def delete_kbase(
        kb_name: str,
        manager: KBManager = Depends(get_kb_manager),
        token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    try:
        manager.get_entry(kb_name)
    except KeyError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Knowledge base '{html_escape(kb_name)}' not found.",
        ) from e
    manager -= kb_name
    await asyncio.to_thread(manager.dump)
    return ResponseMessage(message=f"Removed KB entry '{kb_name}'")
