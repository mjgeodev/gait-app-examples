# -*- coding: utf-8 -*-
"""Graphs CRUD endpoints, scoped to ``/{kb_name}/``."""

import asyncio

from auth import verify_arcgis_token
from fastapi import APIRouter, Depends, HTTPException, status
from get_kb_entry import get_kb_entry
from pydantic import BaseModel

from gait import FlowRepr, Graph, KBEntry, ResponseMessage

router = APIRouter(tags=["Graphs"])


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


class ResponseGraphNames(BaseModel):
    """Response listing available graph names.

    :param names: Sorted list of graph folder names.
    """

    names: list[str]


class ResponseGraph(BaseModel):
    """Response model for a single graph.

    :param name: Graph folder name.
    :param flow_repr: The flow representation for this graph.
    """

    name: str
    flow_repr: FlowRepr


class PatchGraphModel(BaseModel):
    """Pydantic model for partial graph updates.

    :param flow_repr: The flow representation to replace (optional).
    """

    flow_repr: FlowRepr | None = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get(
    "/{kb_name}/graphs",
    response_model=ResponseGraphNames,
    description="List available graph names for the knowledge base",
    summary="List graph names",
    operation_id="get_graph_names",
)
async def get_graph_names(
    kb_entry: KBEntry = Depends(get_kb_entry),
    token: str = Depends(verify_arcgis_token),
) -> ResponseGraphNames:
    names = await asyncio.to_thread(lambda: kb_entry.kbase.graphs.names)
    return ResponseGraphNames(names=names)


@router.get(
    "/{kb_name}/graphs/{graph_name}",
    response_model=ResponseGraph,
    description="Get a graph by name",
    summary="Get a graph",
    operation_id="get_graph",
)
async def get_graph(
    graph_name: str,
    kb_entry: KBEntry = Depends(get_kb_entry),
    token: str = Depends(verify_arcgis_token),
) -> ResponseGraph:
    def _load(graphs, name):
        return graphs[name]

    try:
        graph = await asyncio.to_thread(_load, kb_entry.kbase.graphs, graph_name)
    except (FileNotFoundError, KeyError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e
    return ResponseGraph(
        name=graph.name,
        flow_repr=graph.flow_repr,
    )


@router.put(
    "/{kb_name}/graphs/{graph_name}",
    response_model=ResponseMessage,
    description="Create or update a graph",
    summary="Create or update a graph",
    operation_id="put_graph",
)
async def put_graph(
    graph_name: str,
    body: FlowRepr,
    kb_entry: KBEntry = Depends(get_kb_entry),
    token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    graph = Graph(name=graph_name, flow_repr=body)

    def _save(graphs, name, g):
        graphs[name] = g

    try:
        await asyncio.to_thread(_save, kb_entry.kbase.graphs, graph_name, graph)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e
    return ResponseMessage(message=f"Saved graph '{graph_name}'")


@router.patch(
    "/{kb_name}/graphs/{graph_name}",
    response_model=ResponseMessage,
    description="Partially update a graph",
    summary="Partially update a graph",
    operation_id="patch_graph",
)
async def patch_graph(
    graph_name: str,
    body: PatchGraphModel,
    kb_entry: KBEntry = Depends(get_kb_entry),
    token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    def _load(graphs, name):
        return graphs[name]

    try:
        existing = await asyncio.to_thread(_load, kb_entry.kbase.graphs, graph_name)
    except (FileNotFoundError, KeyError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e

    updated = Graph(
        name=graph_name,
        flow_repr=body.flow_repr if body.flow_repr is not None else existing.flow_repr,
    )

    def _save(graphs, name, g):
        graphs[name] = g

    try:
        await asyncio.to_thread(_save, kb_entry.kbase.graphs, graph_name, updated)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e
    return ResponseMessage(message=f"Updated graph '{graph_name}'")


@router.delete(
    "/{kb_name}/graphs/{graph_name}",
    response_model=ResponseMessage,
    description="Delete a graph",
    summary="Delete a graph",
    operation_id="delete_graph",
)
async def delete_graph(
    graph_name: str,
    kb_entry: KBEntry = Depends(get_kb_entry),
    token: str = Depends(verify_arcgis_token),
) -> ResponseMessage:
    try:

        def _delete(graphs, name):
            del graphs[name]

        await asyncio.to_thread(_delete, kb_entry.kbase.graphs, graph_name)
    except (FileNotFoundError, KeyError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e
    return ResponseMessage(message=f"Deleted graph '{graph_name}'")
