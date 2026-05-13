# -*- coding: utf-8 -*-
"""Layers (metadata) endpoints, scoped to ``/{kb_name}/``."""

import asyncio

from auth import verify_arcgis_token
from fastapi import APIRouter, Depends
from get_kb_entry import get_kb_entry
from models import RequestMetadata, ResponseMetadata

from gait import KBEntry, ResponseMessage

router = APIRouter(tags=["Metadata"])


@router.get(
    "/{kb_name}/metadata",
    response_model=ResponseMetadata,
    description="Load layers metadata",
    summary="Load layers metadata",
    operation_id="get_metadata",
)
async def get_metadata(
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseMetadata:
    return ResponseMetadata(layers=kb_entry.kbase.layers)


@router.put(
    "/{kb_name}/metadata",
    response_model=ResponseMessage,
    description="Save layers metadata",
    summary="Save layers metadata",
    operation_id="put_metadata",
)
async def put_metadata(
        metadata_layers: RequestMetadata,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    kb_entry.kbase.layers = metadata_layers.layers
    await asyncio.to_thread(kb_entry.kbase.layers.dump, kb_entry.kb_path)
    return ResponseMessage(
        message=f"Updated metadata for {kb_entry.name} and reloaded FELFlow.",
    )
