# -*- coding: utf-8 -*-
"""Routes CRUD endpoints, scoped to ``/{kb_name}/``."""

import asyncio

from auth import verify_arcgis_token
from fastapi import APIRouter, Depends
from get_kb_entry import get_kb_entry
from models import (
    RequestRoutes,
    ResponseRoutes,
)

from gait import (
    KBEntry,
    ResponseMessage,
)

router = APIRouter(tags=["Routes"])


@router.get(
    "/{kb_name}/routes",
    response_model=ResponseRoutes,
    description="Load routes",
    summary="Load routes",
    operation_id="get_routes",
)
async def get_routes(
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseRoutes:
    kbase = kb_entry.kbase
    return ResponseRoutes(routes=kbase.routes.routes)


@router.put(
    "/{kb_name}/routes",
    response_model=ResponseMessage,
    description="Save routes",
    summary="Save routes",
    operation_id="put_routes",
)
async def put_routes(
        request_routes: RequestRoutes,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    kbase = kb_entry.kbase
    kbase.routes.routes = request_routes.routes
    await asyncio.to_thread(kbase.routes.dump, kb_entry.kb_path)
    return ResponseMessage(message=f"Saved routes for {kb_entry.name}")
