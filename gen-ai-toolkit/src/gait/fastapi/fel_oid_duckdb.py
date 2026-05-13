"""DuckDB implementation of FELOID for extracting Object IDs using spatial SQL."""

from __future__ import annotations

import logging
from textwrap import dedent
from typing import Optional, Self

from gait import Layers, ResponseFELOID
from gait.fastapi.fel_oid import FELOID
from gait.sql_sanitize import sanitize_identifier, sanitize_where_clause


class FELOIDDuckDB(FELOID):
    """DuckDB-based implementation for FEL OID queries.

    This class uses DuckDB's spatial extension to execute spatial queries
    and extract Object IDs from feature tables.
    """

    def __init__(
        self,
        layers: Layers,
        duckdb_path: str,
        objectid: str = "OBJECTID",
        geometry: str = "geometry",
        logger: Optional[logging.Logger] = None,
    ) -> None:
        """Initialize FELOIDDuckDB instance.

        :param layers: Reference to Layers instance.
        :type layers: Layers
        :param duckdb_path: Path to the DuckDB database file.
        :type duckdb_path: str
        :param geometry: Name of the geometry column
        :type geometry: str
        :param objectid: Name of the OID column
        :type objectid: str
        :param logger: Optional logger instance for logging operations
        :type logger: Optional[logging.Logger]
        """
        self.duckdb = None
        self.layers = layers
        self.duckdb_path = duckdb_path
        self.geometry = sanitize_identifier(geometry)
        self.objectid = sanitize_identifier(objectid)
        self.logger = logger or logging.getLogger(__name__)

    def __enter__(
        self,
    ) -> Self:
        """Enter the context manager (synchronous mode).

        Lazily imports duckdb and ensures spatial extension is loaded.

        :return: Self instance with duckdb loaded
        :rtype: FELOIDDuckDB
        """
        import duckdb

        self.duckdb = duckdb
        self.connection = duckdb.connect(self.duckdb_path, read_only=True)

        # Load spatial extension
        # TODO: Allow passing a custom path to the DuckDB spatial extension library.
        try:
            self.connection.execute("INSTALL spatial;")
        except Exception as e:
            self.logger.debug(f"Spatial extension may already be installed: {e}")
        try:
            self.connection.execute("LOAD spatial;")
        except Exception as e:
            self.logger.exception(f"Failed to LOAD spatial extension: {e}")
            try:
                self.connection.close()
            except Exception:
                # Suppress close errors to preserve original LOAD failure
                pass
            finally:
                self.connection = None
            raise  # Fail fast — spatial queries will not work without this

        return self

    async def __aenter__(
        self,
    ):
        """Enter the async context manager (asynchronous mode).

        Lazily imports duckdb when entering the async context.

        :return: Self instance with duckdb loaded
        :rtype: FELOIDDuckDB
        """
        return self.__enter__()

    def __exit__(
        self,
        exc_type,
        exc_val,
        exc_tb,
    ):
        """Exit the context manager (synchronous mode).

        Closes the DuckDB connection if it is open.

        :param exc_type: Exception type if an exception was raised
        :param exc_val: Exception value if an exception was raised
        :param exc_tb: Exception traceback if an exception was raised
        :return: None (False) to propagate exceptions
        """
        if self.connection is not None:
            try:
                self.connection.close()
            except Exception as e:
                self.logger.warning(f"Error closing DuckDB connection: {e}")
            finally:
                self.connection = None
        return None

    async def __aexit__(
        self,
        exc_type,
        exc_val,
        exc_tb,
    ):
        """Exit the async context manager (asynchronous mode).

        Delegates to __exit__ to close the DuckDB connection.

        :param exc_type: Exception type if an exception was raised
        :param exc_val: Exception value if an exception was raised
        :param exc_tb: Exception traceback if an exception was raised
        :return: None (False) to propagate exceptions
        """
        return self.__exit__(exc_type, exc_val, exc_tb)

    def _get_spatial_relation_function(
        self,
        relation: Optional[str],
    ) -> tuple[str, bool]:
        """Map semantic relation names to DuckDB spatial function names.

        :param relation: Semantic relation name
        :type relation: Optional[str]
        :return: Tuple of (spatial_function_name, is_inverted)
        :rtype: tuple[str, bool]
        """
        match relation:
            case "intersects" | None:
                return "ST_Intersects", False
            case "notIntersects":
                return "ST_Intersects", True
            case "contains":
                return "ST_Contains", False
            case "notContains":
                return "ST_Contains", True
            case "within":
                return "ST_Within", False
            case "notWithin":
                return "ST_Within", True
            case "withinDistance" | "near":
                return "ST_DWithin", False
            case "notWithinDistance":
                return "ST_DWithin", True
            case _:
                return "ST_Intersects", False

    def _convert_distance_to_meters(
        self,
        distance: Optional[float],
        unit: Optional[str],
    ) -> float:
        """Convert distance to meters based on unit.

        :param distance: Distance value
        :type distance: Optional[float]
        :param unit: Unit of measurement
        :type unit: Optional[str]
        :return: Distance in meters
        :rtype: float
        """
        if not distance:
            return 1000.0

        distance_in_meters = distance
        if unit:
            unit_lower = unit.lower()
            if unit_lower in ["km", "kilometers"]:
                distance_in_meters *= 1000
            elif unit_lower in ["ft", "feet"]:
                distance_in_meters *= 0.3048
            elif unit_lower in ["mi", "miles"]:
                distance_in_meters *= 1609.34

        return distance_in_meters

    def _generate_single_layer_sql(
        self,
        layer1: str,
        where1: Optional[str],
    ) -> str:
        """Generate SQL for single-layer attribute query.

        :param layer1: Primary layer name
        :type layer1: str
        :param where1: WHERE clause for filtering
        :type where1: Optional[str]
        :return: SQL query string
        :rtype: str
        """
        table_name = sanitize_identifier(layer1.replace(" ", "_"))
        sanitize_where_clause(where1)
        where_clause = f" WHERE {where1}" if where1 else ""

        return f"""
            SELECT {self.objectid}
            FROM {table_name}{where_clause}
        """.strip()

    def _generate_spatial_join_sql(
        self,
        layer1: str,
        layer2: str,
        where1: Optional[str],
        where2: Optional[str],
        relation: Optional[str],
        distance: Optional[float],
        unit: Optional[str],
    ) -> str:
        """Generate SQL for two-layer spatial relationship query.

        :param layer1: Primary layer name
        :type layer1: str
        :param layer2: Secondary layer name
        :type layer2: str
        :param where1: WHERE clause for primary layer
        :type where1: Optional[str]
        :param where2: WHERE clause for secondary layer
        :type where2: Optional[str]
        :param relation: Spatial relation type
        :type relation: Optional[str]
        :param distance: Distance for distance-based relations
        :type distance: Optional[float]
        :param unit: Unit of measurement
        :type unit: Optional[str]
        :return: SQL query string
        :rtype: str
        """
        table1 = sanitize_identifier(layer1.replace(" ", "_"))
        table2 = sanitize_identifier(layer2.replace(" ", "_"))

        sanitize_where_clause(where1)
        sanitize_where_clause(where2)
        where1_clause = f" WHERE {where1}" if where1 else ""
        where2_clause = f" WHERE {where2}" if where2 else ""

        # Get spatial function and inversion flag
        st_function, is_inverted = self._get_spatial_relation_function(relation)

        # Prevent self-intersections on self-join
        self_join_filter = ""
        if table1 == table2:
            self_join_filter = f" AND L.{self.objectid} != R.{self.objectid}"

        # Build spatial condition
        if st_function == "ST_DWithin":
            distance_meters = self._convert_distance_to_meters(distance, unit)
            spatial_condition = f"{st_function}(L.{self.geometry}, R.{self.geometry}, {distance_meters})"
        else:
            spatial_condition = f"{st_function}(L.{self.geometry}, R.{self.geometry})"

        # Handle inversion (NOT operations)
        if is_inverted:
            # For NOT operations, use LEFT JOIN with NULL check
            return dedent(
                f"""
                WITH LHS AS (
                    SELECT {self.objectid}, {self.geometry}
                    FROM {table1}{where1_clause}
                ),
                RHS AS (
                    SELECT {self.geometry}
                    FROM {table2}{where2_clause}
                ),
                MATCHED AS (
                    SELECT DISTINCT L.{self.objectid}
                    FROM LHS L
                    JOIN RHS R
                    ON {spatial_condition}{self_join_filter}
                )
                SELECT L.{self.objectid}
                FROM LHS L
                LEFT JOIN MATCHED M
                ON L.{self.objectid} = M.{self.objectid}
                WHERE M.{self.objectid} IS NULL
                """
            ).strip()
        else:
            # Regular spatial join
            return dedent(
                f"""
                WITH LHS AS (
                    SELECT {self.objectid}, {self.geometry}
                    FROM {table1}{where1_clause}
                ),
                RHS AS (
                    SELECT {self.geometry}
                    FROM {table2}{where2_clause}
                )
                SELECT DISTINCT L.{self.objectid}
                FROM LHS L
                JOIN RHS R
                ON {spatial_condition}{self_join_filter}
                """
            ).strip()

    def fel_oid(
        self,
        layer1: str,
        where1: Optional[str] = None,
        layer2: Optional[str] = None,
        where2: Optional[str] = None,
        relation: Optional[str] = None,
        distance: Optional[float] = None,
        unit: Optional[str] = None,
    ) -> ResponseFELOID:
        """Extract Object IDs from FEL query results using DuckDB.

        Executes a FEL (Find Existing Location) query using DuckDB spatial SQL
        and returns a list of Object IDs for matched features.

        :param layer1: The primary layer name for the query
        :type layer1: str
        :param where1: Optional WHERE clause for the primary layer
        :type where1: str | None
        :param layer2: Optional secondary layer for spatial relationship query
        :type layer2: str | None
        :param where2: Optional WHERE clause for the secondary layer
        :type where2: str | None
        :param relation: Spatial relationship type (intersects, contains, within, etc.)
        :type relation: str | None
        :param distance: Distance for distance-based spatial relationships
        :type distance: float | None
        :param unit: Unit of measurement for distance parameter
        :type unit: str | None
        :return: Response containing OID list and layer metadata
        :rtype: ResponseFELOID
        """
        if self.duckdb is None or self.connection is None:
            raise RuntimeError("DuckDB not loaded. Use 'with FELOIDDuckDB() as fel:' context manager.")

        # Get the name of the layer in case we have a URI.
        layer_name = next((_.name for _ in self.layers if _.uri == layer1), layer1)

        try:
            # Generate SQL based on query type
            if layer2:
                # Two-layer spatial query
                self.logger.info(f"Spatial query: {layer1} {relation} {layer2}")
                if where1:
                    self.logger.info(f"Layer1 filter: {where1}")
                if where2:
                    self.logger.info(f"Layer2 filter: {where2}")
                if distance and unit:
                    self.logger.info(f"Distance: {distance} {unit}")

                sql = self._generate_spatial_join_sql(layer1, layer2, where1, where2, relation, distance, unit)
            else:
                # Single-layer attribute query
                self.logger.info(f"Attribute query: {layer1}")
                if where1:
                    self.logger.info(f"Filter: {where1}")

                sql = self._generate_single_layer_sql(layer1, where1)

            # Log the SQL
            self.logger.debug(f"SQL:\n{sql}")

            # Execute query and extract OIDs in single pass using numpy
            result = self.connection.execute(sql).fetchnumpy()
            oid_list = result[self.objectid].tolist()

            return ResponseFELOID(
                message=f"Found {len(oid_list)} feature(s)",
                layer_name=layer_name,
                layer_uri=layer1,
                oid_field=self.objectid,
                oid_list=oid_list,
            )

        except Exception as e:
            self.logger.error(f"Error executing DuckDB query: {e}", exc_info=True)
            return ResponseFELOID(
                message=f"Error executing query: {str(e)}",
                layer_name=layer_name,
                layer_uri=layer1,
                oid_field=self.objectid,
                oid_list=[],
            )
