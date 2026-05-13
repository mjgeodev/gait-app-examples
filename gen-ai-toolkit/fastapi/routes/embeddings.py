# -*- coding: utf-8 -*-
"""Embeddings update endpoints.

KB-scoped: ``PUT /{kb_name}/embeddings``
Global: task status, delete, list.
"""

from __future__ import annotations

import asyncio
import logging

from auth import verify_arcgis_token
from deps import get_encoder, get_logger, get_task_manager
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    status,
)
from get_kb_entry import get_kb_entry
from models import ResponseMessage, ResponseTaskCreated

from gait import Encoder, FELTextMeta, KBEntry, TaskInfo, TaskManager, TaskStatus, VSSNumpy

router = APIRouter(tags=["Embeddings"])


# ---------------------------------------------------------------------------
# Background worker
# ---------------------------------------------------------------------------

async def _put_embeddings_background(
        task_id: str,
        task_manager: TaskManager,
        kb_entry: KBEntry,
        encoder: Encoder,
        logger: logging.Logger,
) -> None:
    """Background task to regenerate embeddings for FEL0/1/2."""
    try:
        await task_manager.update_task_status(
            task_id,
            TaskStatus.RUNNING,
            f"Loading FEL data from {kb_entry.name}",
        )

        kbase = kb_entry.kbase

        for level, fel_dir in enumerate(("FEL0", "FEL1", "FEL2")):
            fel: FELTextMeta | None = getattr(kbase, f"fel{level}")
            if not (fel and fel.examples):
                continue
            await task_manager.update_task_status(
                task_id, TaskStatus.RUNNING, f"Generating {fel_dir} embeddings...",
            )
            logger.info(f"Generating {fel_dir} embeddings...")
            texts = [tm.text for tm in fel.examples]
            embeddings = await asyncio.to_thread(encoder.encode_document, texts)
            num_docs, emb_dim = embeddings.shape
            logger.info(f"{fel_dir} has {num_docs} examples, embedding dim is {emb_dim}.")
            vss = VSSNumpy(corpus_embeddings=embeddings)
            setattr(kbase, f"vss{level}", vss)
            await asyncio.to_thread(vss.dump, kb_entry.kb_path, fel_dir)

        logger.info(f"Successfully updated embeddings for {kb_entry.name}")
        await task_manager.update_task_status(
            task_id,
            TaskStatus.COMPLETED,
            f"Successfully updated embeddings for {kb_entry.name}",
        )

    except Exception as e:
        logger.error(
            f"Failed to update embeddings for task {task_id}: {e}",
            exc_info=True,
        )
        await task_manager.update_task_status(
            task_id,
            TaskStatus.FAILED,
            "Failed to update embeddings",
            error=str(e),
        )


# ---------------------------------------------------------------------------
# KB-scoped endpoint
# ---------------------------------------------------------------------------

@router.put(
    "/{kb_name}/embeddings",
    description="Update the embeddings of FEL0/1/2 (async background task)",
    summary="Update the embeddings of FEL0/1/2",
    operation_id="put_embeddings",
    response_model=ResponseTaskCreated,
)
async def put_embeddings(
        background_tasks: BackgroundTasks,
        kb_entry: KBEntry = Depends(get_kb_entry),
        task_manager: TaskManager = Depends(get_task_manager),
        encoder: Encoder = Depends(get_encoder),
        logger: logging.Logger = Depends(get_logger),
        token: str = Depends(verify_arcgis_token),
) -> ResponseTaskCreated:
    task_id = await task_manager.create_task(f"Queued embedding update for {kb_entry.name}")

    background_tasks.add_task(
        _put_embeddings_background,
        task_id,
        task_manager,
        kb_entry,
        encoder,
        logger,
    )

    poll_url = f"/embeddings/status/{task_id}"
    return ResponseTaskCreated(
        message=f"Embedding update task created for {kb_entry.name}",
        task_id=task_id,
        status=TaskStatus.PENDING,
        poll_url=poll_url,
    )


# ---------------------------------------------------------------------------
# Global task management
# ---------------------------------------------------------------------------

@router.get(
    "/embeddings/status/{task_id}",
    description="Get the status of an embeddings update task",
    summary="Get embeddings task status",
    operation_id="get_embeddings_status",
    response_model=TaskInfo,
)
async def get_embeddings_status(
        task_id: str,
        task_manager: TaskManager = Depends(get_task_manager),
        token: str = Depends(verify_arcgis_token),
) -> TaskInfo:
    info = await task_manager.get_task(task_id)
    if info is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )
    return info


@router.delete(
    "/embeddings/status/{task_id}",
    description="Delete a completed or failed embeddings task",
    summary="Delete embeddings task",
    operation_id="delete_embeddings_task",
    response_model=ResponseMessage,
)
async def delete_embeddings_task(
        task_id: str,
        task_manager: TaskManager = Depends(get_task_manager),
        token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    info = await task_manager.get_task(task_id)
    if info is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )
    if info.status == TaskStatus.RUNNING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot delete running task {task_id}",
        )
    await task_manager.delete_task(task_id)
    return ResponseMessage(message=f"Task {task_id} deleted successfully")


@router.get(
    "/embeddings/tasks",
    description="List all embeddings tasks",
    summary="List embeddings tasks",
    operation_id="get_embeddings_tasks",
    response_model=list[TaskInfo],
)
async def get_embeddings_tasks(
        task_manager: TaskManager = Depends(get_task_manager),
        token: str = Depends(verify_arcgis_token),
) -> list[TaskInfo]:
    return await task_manager.list_tasks()
