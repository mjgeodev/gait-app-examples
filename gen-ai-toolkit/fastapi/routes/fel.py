# -*- coding: utf-8 -*-
"""FEL query endpoint, scoped to ``/{kb_name}/``."""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from fastapi import APIRouter, Depends, Request

from gait import (
    Dialog,
    FEL1,
    FEL2,
    FELFlow2,
    Layers,
)
from auth import verify_arcgis_token
from deps import get_executor
from get_kb_entry import get_kb_entry
from gait import KBEntry
from session import get_dialog

router = APIRouter(tags=["FEL"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _name_to_uri(
        layers: Layers,
        name: str | None,
) -> str | None:
    """Convert a layer name to its corresponding URI (case-insensitive)."""
    name_lower = name.lower() if name else ""
    return next((_.uri for _ in layers if _.name.lower() == name_lower), name)


def _get_fel(
        prompt: str,
        kb_entry: KBEntry,
        dialog: Dialog | None,
) -> FEL1 | FEL2 | None:
    """Synchronous FEL processing, designed to run in a thread executor."""
    kbase = kb_entry.kbase

    fel_flow = FELFlow2(
        vss0=kbase.vss0,
        fel0=kbase.fel0,
        vss1=kbase.vss1,
        fel1=kbase.fel1,
        vss2=kbase.vss2,
        fel2=kbase.fel2,
        skills=kbase.skills,
        layers=kbase.layers,
    )
    fel = fel_flow(prompt, dialog=dialog)
    match fel:
        case FEL1():
            fel = FEL1(
                layer=_name_to_uri(kbase.layers, fel.layer),
                where=fel.where,
            )
        case FEL2():
            fel = FEL2(
                layer1=_name_to_uri(kbase.layers, fel.layer1),
                layer2=_name_to_uri(kbase.layers, fel.layer2),
                where1=fel.where1,
                where2=fel.where2,
                relation=fel.relation,
                distance=fel.distance,
                unit=fel.unit,
            )
        case _:
            pass
    return fel


# ---------------------------------------------------------------------------
# FEL Query
# ---------------------------------------------------------------------------

@router.get(
    "/{kb_name}/fel",
    description="Find existing location",
    summary="Find existing location",
    operation_id="get_fel",
)
async def get_fel(
        prompt: str,
        request: Request,
        kb_entry: KBEntry = Depends(get_kb_entry),
        executor: ThreadPoolExecutor = Depends(get_executor),
        token: str = Depends(verify_arcgis_token),
) -> dict[str, Any]:
    loop = asyncio.get_running_loop()
    dialog = get_dialog(request)
    fel = await loop.run_in_executor(
        executor,
        _get_fel,
        prompt,
        kb_entry,
        dialog,
    )
    return fel.model_dump() if fel is not None else {}
