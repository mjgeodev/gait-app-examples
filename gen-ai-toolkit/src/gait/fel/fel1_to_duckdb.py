"""
DuckDB implementation of FEL1ToSQL.
"""
from __future__ import annotations

from .fel1_to_sql import FEL1ToSQL
from .fel_layer import Layer
from ..sql_sanitize import sanitize_identifier, sanitize_where_clause


class FEL1ToDuckDB(FEL1ToSQL):
    """Implementation of FEL1ToSQL for DuckDB SQL dialect.

    This class generates SQL for attribute-based queries using DuckDB syntax.
    It does not perform spatial operations.
    """

    def __call__(
            self,
            layer: Layer,
            where: str,
            st_as: str | None = None,
    ) -> str | None:
        """Generate SQL for FEL1 attribute-based queries using DuckDB syntax.

        :param st_as: Optional geometry format specification. None, WKB, WKT, or GeoJSON.
        :return: SQL string for the attribute-based query or None if the layer was not found.
        :rtype: A str | None
        """
        # Convert layer name to table name.
        table_name = sanitize_identifier(layer.name.replace(" ", "_"))
        # Build the where clause.
        sanitize_where_clause(where)
        where_clause = f"\nWHERE {where}" if where else ""

        select_append = True
        select_columns = []
        match st_as:
            case "WKB":
                select_columns.append(f"ST_AsWKB({self.geometry}) AS '{self.alias}'")
            case "WKT" | "Text":
                select_columns.append(f"ST_AsText({self.geometry}) AS '{self.alias}'")
            case "GeoJSON":
                select_columns.append(f"ST_AsGeoJSON({self.geometry}) AS '{self.alias}'")
            case _:
                select_columns.append(f"{self.objectid}")
                select_append = False

        if select_append:
            display_column = next((_ for _ in layer.columns if _.name == layer.display), None)
            if display_column:
                select_columns.append(display_column.create_select())

            # Add the rest of the columns.
            for column in layer.columns:
                if column.name != layer.display:
                    select_columns.append(column.create_select())

        select_clause = ",\n".join(select_columns)

        return f"SELECT\n{select_clause}\nFROM {table_name}{where_clause}"
