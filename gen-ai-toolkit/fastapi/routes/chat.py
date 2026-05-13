# -*- coding: utf-8 -*-
"""Chat endpoint, scoped to ``/{kb_name}/chat/{graph_name}``."""

import asyncio
from collections import ChainMap
from concurrent.futures import ThreadPoolExecutor
from html import escape as html_escape
from textwrap import dedent

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from gait import ChatResponse, Flow, KBEntry, Graph, Dialog
from auth import verify_arcgis_token
from deps import get_executor, get_logger
from get_kb_entry import get_kb_entry
from models import GetChatResponse
from session import get_dialog, get_session_id
from settings import get_settings

router = APIRouter(tags=["Chat"])


def _get_chat(
    prompt: str,
    graph: Graph,
    param: dict,
    dialog: Dialog | None,
) -> ChatResponse:
    """Synchronous chat processing, designed to run in a thread executor.

    All request-derived values must be resolved on the async thread
    before being passed here to avoid cross-thread access to Request objects.
    """
    start = graph.to_node(param)
    flow = Flow(start=start, dialog=dialog)
    flow(prompt=prompt)
    response = flow.get("chat_response")
    if isinstance(response, ChatResponse):
        return response
    return ChatResponse(
        message=dedent("""
        Cannot reply with an answer.
        Your question could be a violation of content policy.
        Please modify your question and retry.
        """).strip(),
    )


@router.get(
    "/{kb_name}/chat/{graph_name}",
    response_model=GetChatResponse,
    description="Gen AI Chat",
    summary="Gen AI Chat",
    operation_id="get_chat",
)
async def get_chat(
    prompt: str,
    graph_name: str,
    request: Request,
    kb_entry: KBEntry = Depends(get_kb_entry),
    executor: ThreadPoolExecutor = Depends(get_executor),
    logger: logging.Logger = Depends(get_logger),
    token: str = Depends(verify_arcgis_token),
) -> GetChatResponse:
    try:
        _ = kb_entry.kbase.graphs[graph_name]
    except (FileNotFoundError, KeyError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Graph '{html_escape(graph_name)}' not found.",
        ) from e
    session_id = get_session_id(request)
    dialog = get_dialog(request)
    graph = kb_entry.kbase.graphs[graph_name]
    param = ChainMap(vars(kb_entry.kbase), get_settings().model_dump())
    loop = asyncio.get_running_loop()
    try:
        chat_response = await loop.run_in_executor(
            executor,
            _get_chat,
            prompt,
            graph,
            param,
            dialog,
        )
    except Exception as e:
        logger.error(f"Error executing graph '{graph_name}': {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error executing graph '{html_escape(graph_name)}'.",
        ) from e
    return GetChatResponse(
        content=chat_response.model_dump(),
        headers={"X-Session-Id": session_id},
    )
