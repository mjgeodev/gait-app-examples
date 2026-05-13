# -*- coding: utf-8 -*-
"""FEL2 CRUD endpoints, scoped to ``/{kb_name}/``."""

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
    FEL2Item,
    RequestFEL2Items,
    ResponseFEL2Items,
)

router = APIRouter(tags=["FEL2"])


@router.get(
    "/{kb_name}/fel2",
    response_model=ResponseFEL2Items,
    description="Get FEL2 items",
    summary="Get FEL2 items",
    operation_id="get_fel2",
)
async def get_fel2(
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseFEL2Items:
    kbase = kb_entry.kbase
    return ResponseFEL2Items(
        fel2=[FEL2Item.from_text_meta(tm) for tm in kbase.fel2.examples],
    )


@router.put(
    "/{kb_name}/fel2",
    response_model=ResponseMessage,
    description="Put FEL2 items",
    summary="Put FEL2 items",
    operation_id="put_fel2",
)
async def put_fel2(
        fel2_items: RequestFEL2Items,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    kbase = kb_entry.kbase
    kbase.fel2 = FELTextMeta(
        examples=[item.to_text_meta() for item in fel2_items.fel2],
        fel_dir="FEL2",
    )
    await asyncio.to_thread(kbase.fel2.dump, kb_entry.kb_path)
    return ResponseMessage(message=f"Updated FEL2 for {kb_entry.name}")


@router.post(
    "/{kb_name}/fel2",
    response_model=ResponseMessage,
    description="Add FEL2 item",
    summary="Add FEL2 item",
    operation_id="post_fel2",
)
async def post_fel2(
        fel2_item: FEL2Item,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    kbase = kb_entry.kbase
    kbase.fel2 += fel2_item.to_text_meta()
    await asyncio.to_thread(kbase.fel2.dump, kb_entry.kb_path)
    return ResponseMessage(message=f"Added FEL2 entry to {kb_entry.name}")
