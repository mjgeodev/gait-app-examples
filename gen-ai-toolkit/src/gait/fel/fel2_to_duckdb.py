"""
DuckDB implementation of FEL2ToSQL.

https://duckdb.org/2025/08/08/spatial-joins.html
"""
from __future__ import annotations

from textwrap import dedent

from .fel2_to_sql import FEL2ToSQL
from .fel_layer import Layer
from ..sql_sanitize import sanitize_identifier, sanitize_where_clause


class FEL2ToDuckDB(FEL2ToSQL):
    """
    Implementation of FEL2ToSQL for DuckDB spatial SQL dialect.
    
    This class generates SQL for spatial relations using DuckDB's spatial extension functions.
    """

    def _contains(
            self,
            layer1: Layer,
            layer2: Layer,
            where1: str | None = None,
            where2: str | None = None,
            st_as: str | None = None,
    ) -> str | None:
        """
        Generate SQL for the 'contains' spatial relation using DuckDB's ST_Contains function.

        Returns:
            SQL string for the 'contains' relation
        """
        return self._sql(
            "ST_Contains",
            layer1,
            layer2,
            where1,
            where2,
            st_as,
        )

    def _intersects(
            self,
            layer1: Layer,
            layer2: Layer,
            where1: str | None = None,
            where2: str | None = None,
            st_as: str | None = None,
    ) -> str | None:
        """
        Generate SQL for the 'intersects' spatial relation using DuckDB's ST_Intersects function.

        Returns:
            SQL string for the 'intersects' relation
        """
        return self._sql(
            "ST_Intersects",
            layer1,
            layer2,
            where1,
            where2,
            st_as,
        )

    def _within(
            self,
            layer1: Layer,
            layer2: Layer,
            where1: str | None = None,
            where2: str | None = None,
            st_as: str | None = None,
    ) -> str | None:
        """
        Generate SQL for the 'within' spatial relation using DuckDB's ST_Within function.

        Returns:
            SQL string for the 'within' relation
        """
        return self._sql(
            "ST_Within",
            layer1,
            layer2,
            where1,
            where2,
            st_as,
        )

    def _within_distance(
            self,
            layer1: Layer,
            layer2: Layer,
            where1: str | None = None,
            where2: str | None = None,
            distance: float | None = None,
            unit: str | None = None,
            st_as: str | None = None,
    ) -> str | None:
        """
        Generate SQL for the 'withinDistance' spatial relation using DuckDB's ST_DWithin function.

        Returns:
            SQL string for the 'withinDistance' relation
        """
        return self._sql(
            "ST_DWithin",
            layer1,
            layer2,
            where1,
            where2,
            st_as,
            distance,
            unit,
        )

    def _transform(
            self,
            is_dwithin: bool,
            crs_out: str,
    ) -> str:
        return f"ST_Transform({self.geometry},'{self.crs_out}','{crs_out}',always_xy:=TRUE)" \
            if is_dwithin and self.crs_inp != self.crs_out else self.geometry

    def _sql(
            self,
            st_function: str,
            layer1: Layer,
            layer2: Layer,
            where1: str | None = None,
            where2: str | None = None,
            st_as: str | None = None,
            distance: float | None = None,
            unit: str | None = None,
    ) -> str | None:
        objectid = self.objectid
        geometry = self.geometry
        is_dwithin = st_function == "ST_DWithin"
        if is_dwithin and self.crs_inp != self.crs_out:
            geometry = f"ST_Transform({self.geometry},'{self.crs_inp}','{self.crs_out}',always_xy:=TRUE) as '{self.geometry}'"

        where1 = f" WHERE {sanitize_where_clause(where1)}" if where1 else ""
        where2 = f" WHERE {sanitize_where_clause(where2)}" if where2 else ""

        table1 = sanitize_identifier(layer1.name.replace(" ", "_"))
        table2 = sanitize_identifier(layer2.name.replace(" ", "_"))

        # Prevent self-intersections on self-join case
        # self_join_filter = ""
        # if table1 == table2:
        #     self_join_filter = f" AND L.{objectid} != R.{objectid}"

        # Convert distance to meters based on the unit value.
        distance_in_meters = 1000.0
        if distance and unit:
            distance_in_meters = distance
            unit = unit.lower()
            if unit in ['km', 'kilometers']:
                distance_in_meters *= 1000
            elif unit in ['ft', 'feet']:
                distance_in_meters *= 0.3048
            elif unit in ['mi', 'miles']:
                distance_in_meters *= 1609.34

        select_append = True
        select_columns = []
        match st_as:
            case "WKB":
                expr = self._transform(is_dwithin, self.crs_out)
                select_columns.append(f"ST_AsWKB({expr}) AS '{self.alias}'")
            case "WKT" | "Text":
                expr = self._transform(is_dwithin, self.crs_out)
                select_columns.append(f"ST_AsText({expr}) AS '{self.alias}'")
            case "GeoJSON":
                expr = self._transform(is_dwithin, "EPSG:4326")
                select_columns.append(f"ST_AsGeoJSON({expr}) AS '{self.alias}'")
            case _:
                select_columns.append(f"L.{self.objectid}")
                select_append = False

        if select_append:
            display_column = next((_ for _ in layer1.columns if _.name == layer1.display), None)
            if display_column:
                select_columns.append(display_column.create_select())

            # Add the rest of the columns.
            for column in layer1.columns:
                if column.name != layer1.display:
                    select_columns.append(column.create_select())

        select_clause = ",\n".join(select_columns)

        # Use native spatial functions - let DuckDB optimize with SPATIAL_JOIN operator
        # DuckDB v1.3.0+ automatically uses R-tree indexing for spatial joins
        if is_dwithin:
            # Use native ST_DWithin for better performance (~7x faster than ST_Buffer + ST_Intersects)
            on = f"{st_function}(L.{self.geometry}, R.{self.geometry}, {distance_in_meters})"
        else:
            on = f"{st_function}(L.{self.geometry}, R.{self.geometry})"

        # CTE-based approach for pre-filtering and efficient geometry conversion
        # Phase 1: Filter both layers with WHERE clauses
        # Phase 2: Perform spatial join to find matching objectids (DISTINCT to avoid duplicates)
        # Phase 3: Join back to the original table to apply geometry format conversion only to results
        return dedent(
            f"""WITH LHS AS (
    SELECT {objectid}, {geometry}
    FROM {table1}{where1}
    ),
    RHS AS (
    SELECT {geometry}
    FROM {table2}{where2}
    ),
    MID AS (
    SELECT DISTINCT L.{objectid}
    FROM LHS L
    JOIN RHS R
    ON {on}
    )
    SELECT {select_clause}
    FROM {table1} L
    JOIN MID M
    ON L.{objectid} = M.{objectid}"""
        ).strip()
