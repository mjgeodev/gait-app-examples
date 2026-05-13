from __future__ import annotations

import json
from pathlib import Path

from ..dialog import Dialog
from ..field_statistic import STAT_FUNC_DUCKDB
from ..flow import Node
from ..observer import Observer
from ..scratchpad import Scratchpad
from ..sql_sanitize import sanitize_identifier, sanitize_where_clause
from .summ_within import SummarizeWithinModel


class SummarizeWithinDuckdb(Node):
    """Flow node that executes a Summarize Within spatial analysis using DuckDB.

    Reads ``scratchpad.summ_within`` (a :class:`SummarizeWithinModel`), performs
    a spatial join between the polygon layer (layer1) and the summary layer
    (layer2) using ``ST_Within``, computes the requested aggregate statistics
    grouped by each polygon, and stores the resulting pandas DataFrame in
    ``scratchpad.data``.

    The DuckDB spatial extension is used for the ``ST_Within`` predicate.

    :param home_folder: Path to the folder containing the DuckDB database file
        and ``Schema.json``. The database filename is derived from the folder's
        stem with a ``.ddb`` extension. ``Schema.json`` is read to build a mapping
        from layer name to its display field.
    :param crs_inp: Input coordinate reference system for geometry data.
    :param crs_out: Output coordinate reference system for GeoJSON output.
    :param kwargs: Additional keyword arguments passed to :class:`Node`.
    """

    def __init__(
            self,
            home_folder: str | Path | None = None,
            crs_inp: str | None = None,
            crs_out: str | None = None,
            **kwargs,
    ) -> None:
        super().__init__(**kwargs)

        import duckdb

        self.crs_inp = crs_inp or "EPSG:4326"
        self.crs_out = crs_out or "EPSG:4326"

        folder = Path(home_folder)
        db_path = folder / f"{folder.stem}.ddb"
        self.con = duckdb.connect(str(db_path), read_only=True)
        self.con.execute("LOAD spatial;")

        schema_path = folder / "Schema.json"
        with open(schema_path, mode="r", encoding="utf-8") as f:
            schema = json.load(f)
        self.display_fields: dict[str, str] = {
            v["name"]: v["display"] for v in schema.values() if "display" in v
        }

    @staticmethod
    def _build_sql(
            model: SummarizeWithinModel,
            display_fields: dict[str, str] | None = None,
    ) -> str:
        """Build a SQL query for the Summarize Within spatial join.

        Uses two common table expressions (CTEs) to pre-filter each layer
        with its optional WHERE clause, then joins them using ``ST_Within``
        and computes aggregate statistics grouped by each polygon's OBJECTID.
        This avoids field-name conflicts between the two layers.

        :param model: The Summarize Within configuration.
        :param display_fields: Mapping of layer name to its display field name.
        :return: The SQL query string.
        """
        l1 = sanitize_identifier(model.layer1.replace(" ", "_"))
        l2 = sanitize_identifier(model.layer2.replace(" ", "_"))
        sanitize_where_clause(model.where1)
        sanitize_where_clause(model.where2)

        display_fields = display_fields or {}
        l1_display = display_fields.get(model.layer1)

        # --- CTE for layer1 (polygon layer) ---
        cte1_cols = ["OBJECTID", "geometry"]
        if l1_display:
            cte1_cols.append(l1_display)
        cte1_select = ", ".join(cte1_cols)
        cte1 = f"SELECT {cte1_select} FROM {l1}"
        if model.where1:
            cte1 += f" WHERE {model.where1}"

        # --- CTE for layer2 (summary layer) ---
        cte2_cols = ["OBJECTID", "geometry"]
        for fs in model.field_statistics:
            field = sanitize_identifier(fs.field)
            if field not in cte2_cols:
                cte2_cols.append(field)
        cte2_select = ", ".join(cte2_cols)
        cte2 = f"SELECT {cte2_select} FROM {l2}"
        if model.where2:
            cte2 += f" WHERE {model.where2}"

        # --- Aggregate expressions from field_statistics ---
        agg_exprs = []
        for fs in model.field_statistics:
            func = STAT_FUNC_DUCKDB.get(fs.statistic.lower())
            if func:
                field = sanitize_identifier(fs.field)
                alias = f"{fs.statistic.lower()}_{field}"
                sanitize_identifier(alias)
                agg_exprs.append(f"{func}(b.{field}) AS {alias}")

        # --- Final SELECT ---
        select_parts = ["a.OBJECTID"]
        if l1_display:
            select_parts.append(f"a.{l1_display}")
        select_parts.append(f"COUNT(b.OBJECTID) AS count_{l2}")
        select_parts.extend(agg_exprs)
        select_clause = ", ".join(select_parts)

        # --- GROUP BY ---
        group_parts = ["a.OBJECTID"]
        if l1_display:
            group_parts.append(f"a.{l1_display}")
        group_clause = ", ".join(group_parts)

        sql = (
            f"WITH a AS ({cte1}), "
            f"b AS ({cte2}) "
            f"SELECT {select_clause} "
            f"FROM a "
            f"JOIN b ON ST_Within(b.geometry, a.geometry) "
            f"GROUP BY {group_clause} "
            f"ORDER BY a.OBJECTID"
        )
        return sql

    def _build_geojson_sql(
            self,
            model: SummarizeWithinModel,
    ) -> str:
        """Build a SQL query to retrieve the polygon layer geometries.

        :param model: The Summarize Within configuration.
        :return: The SQL query string.
        """
        l1 = sanitize_identifier(model.layer1.replace(" ", "_"))
        l1_display = self.display_fields.get(model.layer1)

        cols = ["ST_AsWKB(geometry) AS geometry", "OBJECTID"]
        if l1_display:
            sanitize_identifier(l1_display)
            cols.append(l1_display)
        select_clause = ", ".join(cols)

        sanitize_where_clause(model.where1)
        sql = f"SELECT {select_clause} FROM {l1}"
        if model.where1:
            sql += f" WHERE {model.where1}"
        return sql

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Execute the Summarize Within spatial query against DuckDB.

        Reads ``scratchpad.summ_within`` (a :class:`SummarizeWithinModel`),
        builds and runs the spatial join SQL and a polygon geometry query,
        and stores the result as a multi-response in ``scratchpad.data``
        with ``scratchpad.dtype="multi"``. The multi-response contains a
        geojson item (polygon geometries) and a table item (aggregation results).

        :param scratchpad: A scratchpad instance.
        :param observer: An Observer instance.
        :param dialog: A Dialog instance.
        :return: The default action string.
        """
        import geopandas as gpd
        import pandas as pd

        model: SummarizeWithinModel = scratchpad.summ_within

        # --- Aggregation query (table) ---
        agg_sql = self._build_sql(model, self.display_fields)
        observer(agg_sql, "DuckDB")

        agg_pdf: pd.DataFrame = self.con.execute(agg_sql).fetchdf()
        observer(f"{len(agg_pdf)} rows", "DuckDB")

        # Drop OBJECTID from table display but keep for centroid join.
        table_item = {
            "dtype": "table",
            "data": agg_pdf.drop(columns=["OBJECTID"]).to_dict(orient="records"),
            "meta": f"{model.layer1} ⊇ {model.layer2}",
        }

        # --- Polygon geometry query (geojson) ---
        geo_sql = self._build_geojson_sql(model)
        observer(geo_sql, "DuckDB")

        geo_pdf: pd.DataFrame = self.con.execute(geo_sql).fetchdf()
        observer(f"{len(geo_pdf)} rows", "DuckDB")

        geo_pdf.geometry = geo_pdf.geometry.apply(bytes)
        geo_pdf.geometry = gpd.GeoSeries.from_wkb(geo_pdf.geometry)
        gdf = gpd.GeoDataFrame(geo_pdf, crs=self.crs_inp)
        gdf = gdf.to_crs(self.crs_out)

        geojson_item = {
            "dtype": "geojson",
            "data": gdf.__geo_interface__,
            "meta": model.layer1,
        }

        # --- Centroid point layer with aggregated values ---
        centroid_gdf = gdf[["OBJECTID", "geometry"]].copy()
        centroid_gdf["geometry"] = centroid_gdf.geometry.centroid
        centroid_gdf = centroid_gdf.merge(agg_pdf, on="OBJECTID")
        centroid_gdf = centroid_gdf.drop(columns=["OBJECTID"])
        centroid_gdf = gpd.GeoDataFrame(centroid_gdf, geometry="geometry")

        centroid_item = {
            "dtype": "geojson",
            "data": centroid_gdf.__geo_interface__,
            "meta": f"{model.layer1} centroids",
        }

        scratchpad.data = [geojson_item, centroid_item, table_item]
        scratchpad.dtype = "multi"
        scratchpad.meta = f"{model.layer1} ⊇ {model.layer2}"
        scratchpad.sql = agg_sql

        return Node.DEFAULT

    def close(
            self,
    ) -> None:
        """Close open resources."""
        self.con.close()
