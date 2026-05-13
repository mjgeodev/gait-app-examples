# -*- coding: utf-8 -*-
"""ArcGIS-specific endpoints (conditional on arcpy availability).

Provides ``/{kb_name}/fel_oid``, ``/{kb_name}/fel_geo``, and
``/{kb_name}/summ_stat`` endpoints that require arcpy.
"""

from __future__ import annotations

import asyncio
import importlib
import os

from fastapi import APIRouter, Depends, Request

router = APIRouter(tags=["ArcGIS"])

if importlib.util.find_spec("arcpy"):
    from gait import (
        ChatDataFEL,
        FELGeoArcpy,
        FELOIDArcpy,
        FieldStatistic,
        Layers,
        ResponseFELGeo,
        ResponseFELOID,
        SummaryStatisticModel,
        generate_small_uuid,
    )
    from auth import verify_arcgis_token
    from get_kb_entry import get_kb_entry
    from gait import KBEntry
    from models import ResponseSummStat


    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _name_to_uri(
        layers: Layers,
        name: str | None,
    ) -> str | None:
        name_lower = name.lower() if name else ""
        return next((_.uri for _ in layers if _.name.lower() == name_lower), name)


    def _fel_oid(
        layers: Layers,
        layer1: str,
        where1: str | None = None,
        layer2: str | None = None,
        where2: str | None = None,
        relation: str | None = None,
        distance: float | None = None,
        unit: str | None = None,
    ) -> ResponseFELOID:
        with FELOIDArcpy(layers) as fel_oid:
            return fel_oid.fel_oid(
                layer1, where1, layer2, where2, relation, distance, unit,
            )


    def _fel_geo(
        layers: Layers,
        layer1: str,
        where1: str | None = None,
        layer2: str | None = None,
        where2: str | None = None,
        relation: str | None = None,
        distance: float | None = None,
        unit: str | None = None,
    ) -> ResponseFELGeo:
        with FELGeoArcpy(layers) as fel_geo:
            return fel_geo.fel_geo(
                layer1, where1, layer2, where2, relation, distance, unit,
            )


    # ------------------------------------------------------------------
    # FEL OID
    # ------------------------------------------------------------------

    @router.get(
        "/{kb_name}/fel_oid",
        response_model=ResponseFELOID,
        description="Get existing location OID",
        summary="Get existing location OID",
        operation_id="get_fel_oid",
    )
    async def get_fel_oid(
        layer1: str,
        request: Request,
        where1: str | None = None,
        layer2: str | None = None,
        where2: str | None = None,
        relation: str | None = None,
        distance: float | None = None,
        unit: str | None = None,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
    ) -> ResponseFELOID:
        layers = kb_entry.kbase.layers
        uri1 = _name_to_uri(layers, layer1)
        uri2 = _name_to_uri(layers, layer2)
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            request.app.state.executor,
            _fel_oid,
            layers, uri1, where1, uri2, where2, relation, distance, unit,
        )


    @router.post(
        "/{kb_name}/fel_oid",
        response_model=ResponseFELOID,
        description="Post existing location OID",
        summary="Post existing location OID",
        operation_id="post_fel_oid",
    )
    async def post_fel_oid(
        chat_data_fel: ChatDataFEL,
        request: Request,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
    ) -> ResponseFELOID:
        layers = kb_entry.kbase.layers
        uri1 = _name_to_uri(layers, chat_data_fel.layer1)
        uri2 = _name_to_uri(layers, chat_data_fel.layer2)
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            request.app.state.executor,
            _fel_oid,
            layers,
            uri1, chat_data_fel.where1,
            uri2, chat_data_fel.where2,
            chat_data_fel.relation, chat_data_fel.distance, chat_data_fel.unit,
        )


    # ------------------------------------------------------------------
    # FEL GEO
    # ------------------------------------------------------------------

    @router.get(
        "/{kb_name}/fel_geo",
        response_model=ResponseFELGeo,
        description="Get existing location GeoJSON",
        summary="Get existing location GeoJSON",
        operation_id="get_fel_geo",
    )
    async def get_fel_geo(
        layer1: str,
        request: Request,
        where1: str | None = None,
        layer2: str | None = None,
        where2: str | None = None,
        relation: str | None = None,
        distance: float | None = None,
        unit: str | None = None,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
    ) -> ResponseFELGeo:
        layers = kb_entry.kbase.layers
        uri1 = _name_to_uri(layers, layer1)
        uri2 = _name_to_uri(layers, layer2)
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            request.app.state.executor,
            _fel_geo,
            layers, uri1, where1, uri2, where2, relation, distance, unit,
        )


    @router.post(
        "/{kb_name}/fel_geo",
        response_model=ResponseFELGeo,
        description="Post existing location GeoJSON",
        summary="Post existing location GeoJSON",
        operation_id="post_fel_geo",
    )
    async def post_fel_geo(
        chat_data_fel: ChatDataFEL,
        request: Request,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
    ) -> ResponseFELGeo:
        layers = kb_entry.kbase.layers
        uri1 = _name_to_uri(layers, chat_data_fel.layer1)
        uri2 = _name_to_uri(layers, chat_data_fel.layer2)
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            request.app.state.executor,
            _fel_geo,
            layers,
            uri1, chat_data_fel.where1,
            uri2, chat_data_fel.where2,
            chat_data_fel.relation, chat_data_fel.distance, chat_data_fel.unit,
        )


    # ------------------------------------------------------------------
    # Summary Statistics
    # ------------------------------------------------------------------

    def _summ_stat(
        layers: Layers,
        summ_stat: SummaryStatisticModel,
        logger,
    ) -> ResponseSummStat:
        import arcpy

        to_delete = []
        try:
            in_features = _name_to_uri(layers, summ_stat.layer)
            out_layer = "out" + generate_small_uuid()
            arcpy.MakeFeatureLayer_management(
                in_features=in_features,
                out_layer=out_layer,
                where_clause=summ_stat.where or "1=1",
            )
            to_delete.append(out_layer)

            statistics_fields = [
                [fs.field, fs.statistic] for fs in summ_stat.field_statistics
            ]
            # "memory" is arcpy's in-memory workspace, not a filesystem path
            out_table = os.path.join("memory", "out" + generate_small_uuid())
            arcpy.Statistics_analysis(
                in_table=out_layer,
                out_table=out_table,
                statistics_fields=statistics_fields,
                case_field=summ_stat.case_field,
                concatenation_separator=":",
            )
            to_delete.append(out_table)

            head = [f.name for f in arcpy.ListFields(out_table)]
            with arcpy.da.SearchCursor(out_table, head) as cursor:
                body = list(cursor)
            return ResponseSummStat(
                message=f"Calculated {len(body)} {'row' if len(body) == 1 else 'rows'}",
                head=head,
                body=body,
            )
        except Exception as e:
            logger.error(f"Cannot get summary statistic: {e}", exc_info=True)
            return ResponseSummStat(message=str(e))
        finally:
            for item in reversed(to_delete):
                try:
                    arcpy.Delete_management(item)
                except Exception as cleanup_exc:
                    logger.warning(f"Failed to delete temporary ArcGIS resource {item!r}: {cleanup_exc}", exc_info=True)


    @router.post(
        "/{kb_name}/summ_stat",
        response_model=ResponseSummStat,
        description="Post summary statistic",
        summary="Post summary statistic",
        operation_id="post_summ_stat",
    )
    async def post_summ_stat(
        summ_stat: SummaryStatisticModel,
        request: Request,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
    ) -> ResponseSummStat:
        layers = kb_entry.kbase.layers
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            request.app.state.executor,
            _summ_stat, layers, summ_stat, request.app.state.logger,
        )


    @router.get(
        "/{kb_name}/summ_stat",
        response_model=ResponseSummStat,
        description="Get summary statistic",
        summary="Get summary statistic",
        operation_id="get_summ_stat",
    )
    async def get_summ_stat(
        layer: str,
        request: Request,
        field_statistics: str | None = None,
        where: str | None = None,
        case_fields: str | None = None,
        kb_entry: KBEntry = Depends(get_kb_entry),
        token: str = Depends(verify_arcgis_token),
    ) -> ResponseSummStat:
        layers = kb_entry.kbase.layers
        case_fields_list = case_fields.split(",") if case_fields else None
        field_statistic_list = []
        if field_statistics:
            for fs in field_statistics.split(","):
                if ":" in fs:
                    field, statistic = fs.split(":")
                    field_statistic_list.append(
                        FieldStatistic(field=field, statistic=statistic)
                    )
                else:
                    field_statistic_list.append(
                        FieldStatistic(field=fs, statistic="COUNT")
                    )
        summ_stat = SummaryStatisticModel(
            layer=layer,
            where=where,
            case_field=case_fields_list,
            field_statistics=field_statistic_list,
        )
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            request.app.state.executor,
            _summ_stat, layers, summ_stat, request.app.state.logger,
        )
