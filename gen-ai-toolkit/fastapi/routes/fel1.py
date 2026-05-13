# -*- coding: utf-8 -*-
"""FEL1 CRUD endpoints, scoped to ``/{kb_name}/``."""

import asyncio

from fastapi import APIRouter, Depends

from gait import (
    FELTextMeta,
    KBEntry,
    ResponseMessage,
)
from auth import verify_arcgis_token
from get_kb_entry import get_kb_entry
from models import (
    FEL1Item,
    RequestFEL1Items,
    ResponseFEL1Items,
)

router = APIRouter(tags=["FEL1"])


@router.get(
    "/{kb_name}/fel1",
    response_model=ResponseFEL1Items,
    description="Get FEL1 items",
    summary="Get FEL1 items",
    operation_id="get_fel1",
)
async def get_fel1(
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseFEL1Items:
    kbase = kb_entry.kbase
    return ResponseFEL1Items(
        fel1=[FEL1Item.from_text_meta(tm) for tm in kbase.fel1.examples],
    )


@router.put(
    "/{kb_name}/fel1",
    response_model=ResponseMessage,
    description="Put FEL1 items",
    summary="Put FEL1 items",
    operation_id="put_fel1",
)
async def put_fel1(
        fel1_items: RequestFEL1Items,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    kbase = kb_entry.kbase
    kbase.fel1 = FELTextMeta(
        examples=[item.to_text_meta() for item in fel1_items.fel1],
        fel_dir="FEL1",
    )
    await asyncio.to_thread(kbase.fel1.dump, kb_entry.kb_path)
    return ResponseMessage(message=f"Updated FEL1 for {kb_entry.name}")


@router.post(
    "/{kb_name}/fel1",
    response_model=ResponseMessage,
    description="Add FEL1 item",
    summary="Add FEL1 item",
    operation_id="post_fel1",
)
async def post_fel1(
        fel1_item: FEL1Item,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    kbase = kb_entry.kbase
    kbase.fel1 += fel1_item.to_text_meta()
    await asyncio.to_thread(kbase.fel1.dump, kb_entry.kb_path)
    return ResponseMessage(message=f"Added FEL1 entry to {kb_entry.name}")
