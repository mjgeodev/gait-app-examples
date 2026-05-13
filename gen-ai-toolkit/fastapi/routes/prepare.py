# -*- coding: utf-8 -*-
"""Prepare endpoints — extract layer metadata from a feature/map service URL.

KB-scoped: ``POST /{kb_name}/prepare``
Uses ``httpx`` to call the ArcGIS REST API directly (no ``arcgis`` package).
"""

from __future__ import annotations

import asyncio
import itertools
import logging
import os
import re
from collections import Counter
from urllib.parse import urlparse
from typing import Dict, List, Optional

import httpx
from auth import verify_arcgis_token
from deps import get_encoder, get_logger, get_task_manager
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from get_kb_entry import get_kb_entry
from models import ResponseTaskCreated
from pydantic import BaseModel, Field

from gait import (Column,
                  ColumnType,
                  Encoder,
                  FEL,
                  FELTextMeta,
                  KBEntry,
                  KBase,
                  Layer,
                  Layers,
                  TaskInfo,
                  TaskManager,
                  TaskStatus,
                  VSSNumpy)

router = APIRouter(tags=["Prepare"])

# ---------------------------------------------------------------------------
# Type / shape mappings (ported from felprepare.py)
# ---------------------------------------------------------------------------

_ESRI_FIELD_TYPE_MAP = {
    "esriFieldTypeBigInteger": "BigInteger",
    "esriFieldTypeDate": "Date",
    "esriFieldTypeDateOnly": "Date",
    "esriFieldTypeDouble": "Double",
    "esriFieldTypeGUID": "GUID",
    "esriFieldTypeGeometry": "Geometry",
    "esriFieldTypeGlobalID": "GlobalID",
    "esriFieldTypeInteger": "Integer",
    "esriFieldTypeOID": "OID",
    "esriFieldTypeSingle": "Single",
    "esriFieldTypeSmallInteger": "SmallInteger",
    "esriFieldTypeString": "String",
}

_ESRI_SHAPE_TYPE_MAP = {
    "esriGeometryPoint": "Point",
    "esriGeometryPolyline": "Polyline",
    "esriGeometryPolygon": "Polygon",
    "esriGeometryMultipoint": "Multipoint",
}

_EXCLUDE_TYPES = frozenset((
    "oid", "guid", "globalid", "geometry", "blob", "raster", "xml",
))

_EXCLUDE_NAMES = frozenset((
    "globalid", "shape", "shape_length", "shape_area",
    "shape__length", "shape__area",
    "st_area(shape)", "st_perimeter(shape)",
    "createdby", "createddate", "editedby", "editeddate",
    "modifiedby", "modifieddate",
    "created_by", "created_date", "edited_by", "edited_date",
    "modified_by", "modified_date",
    "lon", "lat", "longitude", "latitude", "point_x", "point_y",
))


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class RequestPrepareService(BaseModel):
    """Request body for the prepare-from-service endpoint.

    :param url: URL of a feature service or map service.
    :param include_layers: Layer IDs to include (omit to include all).
    :param exclude_layers: Layer IDs to exclude.
    :param exclude_patterns: Regex patterns for excluding fields (layer.field).
    :param aliases: Pattern-replacement pairs for field/layer aliases.
    :param max_records: Maximum records to sample per layer.
    :param max_values: Maximum unique values to collect per field.
    :param max_samples: Maximum FEL samples to generate.
    :param title_threshold: Threshold for title-case detection (0.0-1.0).
    :param gen_full_kb: If True, generate examples and embeddings in addition to metadata.
    """
    url: str
    include_layers: List[int] = Field(default_factory=list)
    exclude_layers: List[int] = Field(default_factory=list)
    exclude_patterns: List[str] = Field(default_factory=list, max_length=50)
    aliases: List[List[str]] = Field(default_factory=list)
    max_records: int = Field(10000, ge=1, le=100_000)
    max_values: int = Field(50, ge=1, le=500)
    max_samples: int = Field(100, ge=1, le=10_000)
    title_threshold: float = Field(0.8, ge=0.0, le=1.0)
    gen_full_kb: bool = True


# ---------------------------------------------------------------------------
# Helper functions (ported from felprepare.py)
# ---------------------------------------------------------------------------

def _round_value(
        v,
        round_range: int = 7,
):
    """Round floating point values to remove precision artifacts."""
    if isinstance(v, float) and v != 0.0:
        r = v
        for n in range(round_range):
            r = round(v, n)
            if abs((v - r) / v) < 1.0e-6:
                break
        return r
    return v


def _is_majority_title_case(
        text_list: list[str],
        threshold: float = 0.8,
        min_word_length: int = 3,
) -> bool:
    """Check if the majority of words are in title case."""
    if not text_list:
        return False
    total = 0
    title = 0
    for text in text_list:
        for word in re.findall(r"[a-zA-Z]+", text):
            if len(word) >= min_word_length:
                total += 1
                if word.istitle():
                    title += 1
    if total == 0:
        return False
    return (title / total) > threshold


def _is_excluded(
        text: str,
        patterns: list[re.Pattern],
) -> bool:
    """Check if a field matches any exclusion pattern."""
    return any(p.match(text) for p in patterns)


def _get_alias(
        text: str,
        alias: str,
        aliases_patterns: list,
) -> str:
    """Get the appropriate alias using pattern matching."""
    text = text.strip()
    for pattern, value in aliases_patterns:
        if pattern.match(text):
            return re.sub(pattern, value, text)
    return alias


def _desc_columns(
        properties: dict,
        layer_name: str,
        exclude_patterns: list[re.Pattern],
        aliases_patterns: list,
        logger: logging.Logger,
) -> list[dict]:
    """Extract column metadata from a feature layer's REST JSON properties.

    Returns a list of dicts with keys matching Column fields.
    """
    fields = properties.get("fields")
    if not fields:
        logger.warning(f"Layer '{layer_name}' has no 'fields' property; skipping.")
        return []
    columns = []
    for field in fields:
        hints = []
        keyval: Dict[str, str] = {}
        minmax: List = []
        layer_field = f"{layer_name}.{field['name']}"
        dtype = _ESRI_FIELD_TYPE_MAP.get(field["type"], field["type"])

        if dtype.lower() in _EXCLUDE_TYPES:
            continue
        if field["name"].lower() in _EXCLUDE_NAMES:
            continue
        if _is_excluded(layer_field, exclude_patterns):
            continue

        # Skip shape length/area fields
        geom_props = properties.get("geometryProperties")
        if geom_props:
            if field["name"] == geom_props.get("shapeLengthFieldName", ""):
                continue
            if field["name"] == geom_props.get("shapeAreaFieldName", ""):
                continue

        alias = field.get("alias", field["name"]).replace("_", " ")
        alias = _get_alias(layer_field, alias, aliases_patterns)

        domain = field.get("domain")
        if domain:
            if domain.get("type") == "codedValue":
                for cv in domain.get("codedValues", []):
                    code = str(cv["code"]).strip()
                    name = str(cv["name"]).strip()
                    keyval[code] = name
                    hints.append(f"Set {field['name']} to '{code}' for '{name}'.")
            elif domain.get("type") == "range":
                minmax = domain.get("range", [])
                if len(minmax) == 2:
                    hints.append(f"Range is from {minmax[0]} to {minmax[1]}")

        desc = field.get("description")
        if desc:
            hints.append(desc)

        logger.info(f"  Field: {field['name']} ({dtype}) alias={alias}")

        columns.append(dict(
            name=field["name"],
            alias=alias.lower(),
            dtype=dtype,
            minmax=minmax,
            keyval=keyval,
            hints=hints,
            values=[],
        ))

    return columns


def _add_values_hints(
        columns: list[dict],
        counters: list[Counter],
        max_values: int,
        title_threshold: float,
        logger: logging.Logger,
) -> None:
    """Populate column values and add SQL hints based on value analysis."""
    for column, counter in zip(columns, counters):
        column["values"].extend([v for (v, _) in counter.most_common(max_values)])
        vals = column["values"]
        hints = column["hints"]

        if not vals:
            continue

        if "Integer" in column["dtype"]:
            text = vals[0]
            orig = text
            for k, v in column["keyval"].items():
                orig = k
                text = v.lower()
                break
            cast_as = ColumnType.TYPE_MAPPING.get(column["dtype"], column["dtype"])
            hints.append(
                f"ALWAYS use SQL CAST AS {cast_as} when comparing a value with the column {column['name']}."
            )
            hints.append(
                f"For example: given >>{column['alias']} is {text}<< becomes >>{column['name']} = cast({orig} as {cast_as})<<"
            )
        elif column["keyval"] and column["dtype"].lower() == "string":
            hints.append(
                f"NEVER use SQL LIKE in the WHERE clause for the values of the column {column['name']}."
            )
            for k, v in column["keyval"].items():
                hints.append(
                    f"For example: given >>{column['alias']} is {v.lower()}<< ALWAYS becomes >>{column['name']} = '{k}'<<"
                )
                break
        elif all(v.isupper() for v in vals):
            text = vals[0]
            hints.append(
                f"Make sure to uppercase the compared values of the column {column['name']} in the where clause."
            )
            hints.append(f"For example: given the value >>{text.lower()}<< becomes >>{text}<<")
        elif all(v.islower() for v in vals):
            text = vals[0]
            hints.append(
                f"Make sure to lowercase the compared values of the column {column['name']} in the where clause."
            )
            hints.append(f"For example: given the value >>{text.upper()}<< becomes >>{text}<<")
        elif _is_majority_title_case(vals, title_threshold):
            hints.append(
                f"Make sure to use the SQL LIKE in the WHERE clause for the values of the column {column['name']}."
            )
            line = vals[0]
            text = line.split(" ")[0]
            hints.append(
                f"For example: given >>{text.lower()}<< becomes >>{column['name']} LIKE '%{text}%'<<"
            )


def _add_domains_to_values(
        columns: list[dict],
) -> None:
    """Merge domain coded values into the column values list, preserving order."""
    for column in columns:
        existing = set(column["values"])
        for k in column["keyval"]:
            if k not in existing:
                column["values"].append(k)


# ---------------------------------------------------------------------------
# httpx-based REST API helpers
# ---------------------------------------------------------------------------

_MAX_CONCURRENT_LAYERS = 5
VERIFY_SSL = os.getenv("ARCGIS_VERIFY_SSL", "False").lower() == "true"


def _build_headers(
        referer: str | None = None,
) -> dict:
    """Build HTTP headers with optional token and referer."""
    headers = {"Accept": "application/json"}
    if referer:
        headers["Referer"] = referer
    return headers


async def _get_json(
        client: httpx.AsyncClient,
        url: str,
        token: str | None = None,
        params: dict | None = None,
) -> dict:
    """Fetch JSON from an ArcGIS REST endpoint with error handling."""
    if params is None:
        params = {"f": "json"}
    elif "f" not in params:
        params["f"] = "json"
    if token:
        params["token"] = token
    resp = await client.get(url, params=params)
    resp.raise_for_status()
    data = resp.json()
    if "error" in data:
        raise RuntimeError(f"ArcGIS REST error at {url}: {data['error']}")
    return data


async def _desc_values_async(
        client: httpx.AsyncClient,
        token: str | None,
        layer_url: str,
        layer_name: str,
        columns: list[dict],
        max_records: int,
        max_values: int,
        title_threshold: float,
        logger: logging.Logger,
) -> None:
    """Sample values from a feature layer via REST and populate columns."""
    counters = [Counter() for _ in columns]
    try:
        col_names = [c["name"] for c in columns]
        result = await _get_json(client, f"{layer_url}/query", token, params={
            "where": "1=1",
            "outFields": ",".join(col_names),
            "returnGeometry": "false",
            "resultRecordCount": str(max_records),
        })

        for feature in result.get("features", []):
            attrs = feature.get("attributes", {})
            for counter, name in zip(counters, col_names):
                v = attrs.get(name)
                if v is not None:
                    v = _round_value(v)
                    key = str(v).strip()
                    if key:
                        counter[key] += 1
    except Exception as e:
        logger.warning(f"Query error on {layer_name}: {e}")

    _add_values_hints(columns, counters, max_values, title_threshold, logger)


# ---------------------------------------------------------------------------
# Core prepare logic
# ---------------------------------------------------------------------------

async def _process_single_layer(
        client: httpx.AsyncClient,
        token: str | None,
        semaphore: asyncio.Semaphore,
        service_url: str,
        svc_layer: dict,
        name_parts: list[str],
        req: RequestPrepareService,
        exclude_patterns: list[re.Pattern],
        aliases_patterns: list,
        logger: logging.Logger,
) -> Layer | None:
    """Fetch metadata and sample values for a single layer. Returns None if skipped."""
    hierarchical_name = "__".join(name_parts)
    display_name = " / ".join(name_parts)
    layer_url = f"{service_url}/{svc_layer['id']}"

    async with semaphore:
        logger.info(f"Processing layer: {display_name}")
        properties = await _get_json(client, layer_url, token)

        col_dicts = _desc_columns(
            properties, hierarchical_name, exclude_patterns, aliases_patterns, logger,
        )
        if not col_dicts:
            logger.warning(f"Skipping {display_name}: no eligible columns.")
            return None

        await _desc_values_async(
            client, token, layer_url, hierarchical_name, col_dicts,
            req.max_records, req.max_values, req.title_threshold, logger,
        )
        _add_domains_to_values(col_dicts)

    columns = [
        Column(
            name=c["name"],
            alias=c["alias"],
            dtype=c["dtype"],
            minmax=c["minmax"],
            keyval=c["keyval"],
            hints=c["hints"],
            values=c["values"],
        )
        for c in col_dicts
        if c["values"]
    ]
    if not columns:
        logger.warning(f"Skipping {display_name}: no columns with values.")
        return None

    geometry_type = properties.get("geometryType", "")
    stype = _ESRI_SHAPE_TYPE_MAP.get(geometry_type, geometry_type)
    display = properties.get("displayField", columns[0].name)
    if not any(display == col.name for col in columns):
        display = columns[0].name

    alias = _get_alias(hierarchical_name, display_name, aliases_patterns)
    summary = properties.get("description", "")
    hints = [summary] if summary else []

    return Layer(
        name=hierarchical_name,
        alias=alias.lower().replace("_", " "),
        stype=stype,
        display=display,
        subtype=properties.get("subtypeField", ""),
        columns=columns,
        hints=hints,
        uri=layer_url,
    )


async def _prepare_from_service(
        req: RequestPrepareService,
        token: str | None,
        referer: str | None,
        auth_portal_url: str | None,
        logger: logging.Logger,
) -> Layers:
    """Connect to a feature/map service via REST and extract Layers metadata."""
    # Only pass token/referer when the service is on the same host as the portal.
    # When auth_portal_url is unknown (e.g. auth disabled), clear credentials
    # so they are never leaked to an arbitrary service host.
    if auth_portal_url:
        portal_host = urlparse(auth_portal_url).netloc
        service_host = urlparse(req.url).netloc
        if portal_host != service_host:
            logger.info(f"Service host ({service_host}) differs from portal ({portal_host}); skipping token/referer.")
            token = None
            referer = None
    else:
        token = None
        referer = None
    headers = _build_headers(referer)
    exclude_patterns = [re.compile(p) for p in req.exclude_patterns]
    aliases_patterns = [(re.compile(f"^{k}$"), v) for k, v in req.aliases]

    service_url = req.url.rstrip("/")
    include_ids = set(req.include_layers) if req.include_layers else set()
    exclude_ids = set(req.exclude_layers) if req.exclude_layers else set()

    def _is_included(
            sl: dict,
    ) -> bool:
        if not include_ids:
            return True
        return sl["id"] in include_ids

    async with httpx.AsyncClient(headers=headers, timeout=120.0, verify=VERIFY_SSL) as client:
        service_info = await _get_json(client, service_url, token)

        service_layers = service_info.get("layers", [])
        if not service_layers:
            logger.warning("No layers found in service metadata.")
            return Layers(layers=[])

        # Build parent lookup for hierarchical names
        layer_by_id = {sl["id"]: sl for sl in service_layers}

        def _build_full_name(sl: dict) -> list[str]:
            parts = [sl["name"]]
            parent_id = sl.get("parentLayerId", -1)
            while parent_id is not None and parent_id != -1 and parent_id in layer_by_id:
                parts.insert(0, layer_by_id[parent_id]["name"])
                parent_id = layer_by_id[parent_id].get("parentLayerId", -1)
            return parts

        # Layer types that cannot be queried (group layers, etc.)
        _NON_QUERYABLE_TYPES = {"Group Layer"}

        # Filter layers before fetching
        candidates = [
            sl for sl in service_layers
            if _is_included(sl)
               and (not exclude_ids or sl["id"] not in exclude_ids)
               and sl.get("type", "") not in _NON_QUERYABLE_TYPES
               and not sl.get("subLayerIds")
        ]

        # Precompute full names for each candidate
        candidate_full_names = [_build_full_name(sl) for sl in candidates]

        # Fetch layer metadata and sample values concurrently
        semaphore = asyncio.Semaphore(_MAX_CONCURRENT_LAYERS)
        tasks = [
            _process_single_layer(
                client, token, semaphore, service_url, sl, fn, req,
                exclude_patterns, aliases_patterns, logger,
            )
            for sl, fn in zip(candidates, candidate_full_names)
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

    layers: list[Layer] = []
    for sl, fn, result in zip(candidates, candidate_full_names, results):
        if isinstance(result, Exception):
            full_name = " / ".join(fn)
            logger.warning(f"Error processing layer {full_name} (id={sl['id']}): {result}")
        elif result is not None:
            layers.append(result)

    return Layers(layers=layers)


def _generate_examples_and_embeddings(
        fel_layers: Layers,
        kbase: KBase,
        max_samples: int,
        encoder: Encoder,
        logger: logging.Logger,
) -> None:
    """Generate FEL0/1/2 examples and embeddings (CPU-bound).

    New examples are appended to existing KBase FEL/VSS data.
    """
    kb_path = kbase.kb_path
    fel = FEL(layers=fel_layers, use_ilike=False)

    # FEL0
    fel0_items = [fel.create_line_1().to_fel0() for _ in range(max_samples // 2)]
    fel0_items += [fel.create_line_2().to_fel0() for _ in range(max_samples // 2)]
    for layer in fel_layers.layers:
        if layer.has_subtype:
            for code, name in layer.code_name_items():
                fel0_items.append(layer.create_fel_line(code=code, name=name).to_fel0())
        else:
            fel0_items.append(layer.create_fel_line().to_fel0())
    for layer1, layer2 in itertools.combinations(fel_layers.layers, 2):
        fel0_items.append(fel.create_line_2(layer1, layer2).to_fel0())

    # FEL1
    fel1_items = [fel.create_line_1() for _ in range(max_samples)]
    for layer in fel_layers:
        if layer.has_subtype:
            for code, name in layer.code_name_items():
                fel1_items.append(layer.create_fel_line(code=code, name=name))
        else:
            fel1_items.append(layer.create_fel_line())

    # FEL2
    fel2_items = [fel.create_line_2() for _ in range(max_samples)]
    for layer1, layer2 in itertools.combinations(fel_layers.layers, 2):
        fel2_items.append(fel.create_line_2(layer1, layer2))

    # Append new examples/embeddings to existing KBase FEL/VSS data
    new_items = {"FEL0": fel0_items, "FEL1": fel1_items, "FEL2": fel2_items}
    existing_fel = {"FEL0": kbase.fel0, "FEL1": kbase.fel1, "FEL2": kbase.fel2}
    existing_vss = {"FEL0": kbase.vss0, "FEL1": kbase.vss1, "FEL2": kbase.vss2}

    for fel_dir, items in new_items.items():
        # Merge with existing text meta
        fel_text_meta = existing_fel.get(fel_dir) or FELTextMeta(fel_dir=fel_dir)
        existing_count = len(fel_text_meta.examples)
        fel_text_meta.examples.extend(items)
        logger.info(f"Saving {fel_dir} ({existing_count} existing + {len(items)} new = {len(fel_text_meta.examples)} total examples).")
        fel_text_meta.dump(kb_path)

        # Encode new items and merge with existing embeddings
        texts = [tm.text for tm in items]
        new_embeddings = encoder.encode_document(texts)
        vss = existing_vss.get(fel_dir) or VSSNumpy()
        vss += new_embeddings
        num_docs, emb_dim = vss.corpus_embeddings.shape
        logger.info(f"{fel_dir}: {num_docs} total examples, embedding dim {emb_dim}.")
        vss.dump(kb_path, fel_dir)

    # Update kbase references
    kbase.fel0 = existing_fel.get("FEL0") or FELTextMeta(fel_dir="FEL0")
    kbase.vss0 = existing_vss.get("FEL0") or VSSNumpy()
    kbase.fel1 = existing_fel.get("FEL1") or FELTextMeta(fel_dir="FEL1")
    kbase.vss1 = existing_vss.get("FEL1") or VSSNumpy()
    kbase.fel2 = existing_fel.get("FEL2") or FELTextMeta(fel_dir="FEL2")
    kbase.vss2 = existing_vss.get("FEL2") or VSSNumpy()


# ---------------------------------------------------------------------------
# Background worker
# ---------------------------------------------------------------------------

async def _prepare_background(
        task_id: str,
        task_manager: TaskManager,
        kb_entry: KBEntry,
        req: RequestPrepareService,
        token: str | None,
        referer: str | None,
        auth_portal_url: str | None,
        encoder: Encoder | None,
        logger: logging.Logger,
) -> None:
    """Background task that runs the full prepare pipeline."""
    try:
        await task_manager.update_task_status(
            task_id, TaskStatus.RUNNING,
            f"Extracting layers from {req.url}",
        )

        fel_layers = await _prepare_from_service(req, token, referer, auth_portal_url, logger)

        if not fel_layers.has_layers:
            await task_manager.update_task_status(
                task_id, TaskStatus.FAILED,
                "No eligible layers found in the service.",
            )
            return

        # Extend existing layers with new ones and persist
        kbase = kb_entry.kbase
        kbase.layers = (kbase.layers or Layers(layers=[])) + fel_layers
        await asyncio.to_thread(kbase.layers.dump, kb_entry.kb_path)
        logger.info(f"Saved Layers.json to {kb_entry.kb_path} ({len(kbase.layers.layers)} total layer(s)).")

        if req.gen_full_kb and encoder is not None:
            await task_manager.update_task_status(
                task_id, TaskStatus.RUNNING,
                "Generating examples and embeddings...",
            )
            await asyncio.to_thread(
                _generate_examples_and_embeddings,
                kbase.layers, kbase, req.max_samples, encoder, logger,
            )

        await task_manager.update_task_status(
            task_id, TaskStatus.COMPLETED,
            f"Added {len(fel_layers.layers)} layer(s), total {len(kbase.layers.layers)} for {kb_entry.name}.",
        )

    except Exception as e:
        logger.error(f"Prepare failed for task {task_id}: {e}", exc_info=True)
        await task_manager.update_task_status(
            task_id, TaskStatus.FAILED, "Prepare failed.", error=str(e),
        )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

async def _enqueue_prepare(
        body: RequestPrepareService,
        background_tasks: BackgroundTasks,
        request: Request,
        kb_entry: KBEntry,
        token: str | None,
        task_manager: TaskManager,
        encoder: Encoder | None,
        logger: logging.Logger,
) -> ResponseTaskCreated:
    """Shared logic for enqueueing a prepare background task."""
    task_id = await task_manager.create_task(
        f"Queued prepare for {kb_entry.name} from {body.url}",
    )

    if not body.gen_full_kb:
        encoder = None
    referer = str(request.base_url)
    matched_portal = getattr(request.state, "auth_portal", None)
    auth_portal_url = matched_portal.portal_url if matched_portal else None

    background_tasks.add_task(
        _prepare_background,
        task_id,
        task_manager,
        kb_entry,
        body,
        token,
        referer,
        auth_portal_url,
        encoder,
        logger,
    )

    poll_url = f"/{kb_entry.name}/prepare/status/{task_id}"
    return ResponseTaskCreated(
        message=f"Prepare task created for {kb_entry.name}",
        task_id=task_id,
        status=TaskStatus.PENDING,
        poll_url=poll_url,
    )


@router.post(
    "/{kb_name}/prepare",
    description="Prepare layers metadata from a feature/map service URL (async background task)",
    summary="Prepare layers from service URL (POST)",
    operation_id="post_prepare",
    response_model=ResponseTaskCreated,
)
async def post_prepare(
        body: RequestPrepareService,
        background_tasks: BackgroundTasks,
        request: Request,
        kb_entry: KBEntry = Depends(get_kb_entry),
        task_manager: TaskManager = Depends(get_task_manager),
        encoder: Encoder = Depends(get_encoder),
        logger: logging.Logger = Depends(get_logger),
        token: str = Depends(verify_arcgis_token),
) -> ResponseTaskCreated:
    return await _enqueue_prepare(body, background_tasks, request, kb_entry, token, task_manager, encoder, logger)


@router.get(
    "/{kb_name}/prepare",
    description="Prepare layers metadata from a feature/map service URL (async background task)",
    summary="Prepare layers from service URL (GET)",
    operation_id="get_prepare",
    response_model=ResponseTaskCreated,
)
async def get_prepare(
        background_tasks: BackgroundTasks,
        request: Request,
        url: str = Query(..., description="URL of a feature service or map service"),
        include_layers: Optional[List[int]] = Query(None, description="Layer IDs to include (omit to include all)"),
        exclude_layers: Optional[List[int]] = Query(None, description="Layer IDs to exclude"),
        exclude_patterns: Optional[
            List[str]] = Query(None, description="Regex patterns for excluding fields (layer.field)"),
        max_records: int = Query(10000, ge=1, le=100_000, description="Maximum records to sample per layer"),
        max_values: int = Query(50, ge=1, le=500, description="Maximum unique values to collect per field"),
        max_samples: int = Query(100, ge=1, le=10_000, description="Maximum FEL samples to generate"),
        title_threshold: float = Query(0.8, ge=0.0, le=1.0, description="Threshold for title-case detection (0.0-1.0)"),
        gen_full_kb: bool = Query(True, description="If True, generate examples and embeddings in addition to metadata"),
        kb_entry: KBEntry = Depends(get_kb_entry),
        task_manager: TaskManager = Depends(get_task_manager),
        encoder: Encoder = Depends(get_encoder),
        logger: logging.Logger = Depends(get_logger),
        token: str = Depends(verify_arcgis_token),
) -> ResponseTaskCreated:
    body = RequestPrepareService(
        url=url,
        include_layers=include_layers or [],
        exclude_layers=exclude_layers or [],
        exclude_patterns=exclude_patterns or [],
        max_records=max_records,
        max_values=max_values,
        max_samples=max_samples,
        title_threshold=title_threshold,
        gen_full_kb=gen_full_kb,
    )
    return await _enqueue_prepare(body, background_tasks, request, kb_entry, token, task_manager, encoder, logger)


@router.get(
    "/{kb_name}/prepare/status/{task_id}",
    description="Get the status of a prepare task",
    summary="Get prepare task status",
    operation_id="get_prepare_status",
    response_model=TaskInfo,
)
async def get_prepare_status(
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
