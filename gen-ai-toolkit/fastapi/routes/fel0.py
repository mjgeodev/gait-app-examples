# -*- coding: utf-8 -*-
"""FEL0 CRUD endpoints, scoped to ``/{kb_name}/``."""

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
    FEL0Item,
    RequestFEL0Items,
    ResponseFEL0Items,
)

router = APIRouter(tags=["FEL0"])


@router.get(
    "/{kb_name}/fel0",
    response_model=ResponseFEL0Items,
    description="Get FEL0 items",
    summary="Get FEL0 items",
    operation_id="get_fel0",
)
async def get_fel0(
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseFEL0Items:
    kbase = kb_entry.kbase
    return ResponseFEL0Items(
        fel0=[FEL0Item.from_text_meta(tm) for tm in kbase.fel0.examples],
    )


@router.put(
    "/{kb_name}/fel0",
    response_model=ResponseMessage,
    description="Put FEL0 items",
    summary="Put FEL0 items",
    operation_id="put_fel0",
)
async def put_fel0(
        fel0_items: RequestFEL0Items,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    kbase = kb_entry.kbase
    kbase.fel0 = FELTextMeta(
        examples=[item.to_text_meta() for item in fel0_items.fel0],
        fel_dir="FEL0",
    )
    await asyncio.to_thread(kbase.fel0.dump, kb_entry.kb_path)
    return ResponseMessage(message=f"Updated FEL0 for {kb_entry.name}")


@router.post(
    "/{kb_name}/fel0",
    response_model=ResponseMessage,
    description="Add FEL0 item",
    summary="Add FEL0 item",
    operation_id="post_fel0",
)
async def post_fel0(
        fel0_item: FEL0Item,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    kbase = kb_entry.kbase
    kbase.fel0 += fel0_item.to_text_meta()
    await asyncio.to_thread(kbase.fel0.dump, kb_entry.kb_path)
    return ResponseMessage(message=f"Added FEL0 entry to {kb_entry.name}")
