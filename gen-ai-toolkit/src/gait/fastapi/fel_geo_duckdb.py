"""DuckDB implementation of FELGeo for extracting GeoJSON features from spatial tables."""

from __future__ import annotations

import logging
from typing import Optional, Self

from .fel_geo import FELGeo
from .response_fel_geo import ResponseFELGeo
from ..fel import FEL1ToDuckDB, FEL2ToDuckDB, Layers


class FELGeoDuckDB(FELGeo):
    """DuckDB-based implementation for FEL Geo queries.

    This class uses DuckDB's spatial extension to execute spatial queries
    and extract geographic data as GeoJSON FeatureCollection from spatial tables.
    """

    def __init__(
        self,
        layers: Layers,
        duckdb_path: str,
        objectid: str = "OBJECTID",
        geometry: str = "geometry",
        alias: str = "geometry",
        crs_inp: str | None = None,
        crs_out: str | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        """Initialize FELGeoDuckDB instance.

        :param layers: Reference to Layers instance.
        :type layers: Layers
        :param duckdb_path: Path to the DuckDB database file.
        :type duckdb_path: str
        :param geometry: Name of the geometry column
        :type geometry: str
        :param objectid: Name of the OID column
        :type objectid: str
        :param alias: Alias for the geometry column
        :type alias: str
        :param crs_inp: Input CRS for geometry data
        :type crs_inp: str | None
        :param crs_out: Output CRS for geometry data
        :type crs_out: str | None
        :param logger: Optional logger instance for logging operations
        :type logger: Optional[logging.Logger]
        """
        self.duckdb = None
        self.connection = None
        self.layers = layers
        self.duckdb_path = duckdb_path
        self.fel1_to_sql = FEL1ToDuckDB(objectid, geometry, alias)
        self.fel2_to_sql = FEL2ToDuckDB(objectid, geometry, alias, crs_inp, crs_out)
        self.logger = logger or logging.getLogger(__name__)

    def __enter__(
        self,
    ) -> Self:
        """Enter the context manager (synchronous mode).

        Lazily imports duckdb and ensures spatial extension is loaded.

        :return: Self instance with duckdb loaded
        :rtype: FELGeoDuckDB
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

    def __exit__(
        self,
        exc_type,
        exc_val,
        exc_tb,
    ) -> bool:
        """Exit the context manager and close connection."""
        if self.connection:
            try:
                self.connection.close()
            finally:
                self.connection = None
        return False

    async def __aenter__(
        self,
    ) -> Self:
        """Enter the async context manager (asynchronous mode).

        Lazily imports duckdb when entering the async context.

        :return: Self instance with duckdb loaded
        :rtype: FELGeoDuckDB
        """
        return self.__enter__()

    async def __aexit__(
        self,
        exc_type,
        exc_val,
        exc_tb,
    ) -> bool:
        """Exit the async context manager and close connection."""
        return self.__exit__(exc_type, exc_val, exc_tb)

    def fel_geo(
        self,
        layer1: str,
        where1: Optional[str] = None,
        layer2: Optional[str] = None,
        where2: Optional[str] = None,
        relation: Optional[str] = None,
        distance: Optional[float] = None,
        unit: Optional[str] = None,
    ) -> ResponseFELGeo:
        """Extract geographic data from FEL query results (synchronous).

        Executes a FEL (Find Existing Location) query and returns geographic
        data as a GeoJSON FeatureCollection for matched features in the primary layer.
        Requires ``geopandas`` and ``shapely``, which are lazily imported at call time
        (install the ``duckdb`` extra: ``pip install "gen-ai-toolkit[duckdb]"``).

        :param layer1: The primary layer URI for the query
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
        :return: Response containing GeoJSON FeatureCollection and layer metadata
        :rtype: ResponseFELGeo
        """

        import geopandas as gpd
        from shapely import from_wkb

        if self.duckdb is None or self.connection is None:
            raise RuntimeError("DuckDB not loaded. Use 'with FELGeoDuckDB() as fel:' context manager.")

        # Initialize empty GeoJSON
        geo_json = {
            "type": "FeatureCollection",
            "features": [],
        }

        _layer1 = self.layers.find_layer(layer1)
        if _layer1 is None:
            return ResponseFELGeo(
                message=f"Cannot find layer: {layer1}",
                layer_name=layer1,
                layer_uri=layer1,
                geo_json=geo_json,
            )
        try:

            _layer2 = self.layers.find_layer(layer2)
            if _layer2 is None:
                sql = self.fel1_to_sql(_layer1, where1, "WKB")
            else:
                sql = self.fel2_to_sql(_layer1, _layer2, where1, where2, relation, distance, unit, "WKB")

            self.logger.debug(f"SQL:\n{sql}")

            # Execute a query and fetch results as a dictionary
            df = self.connection.execute(sql).df()

            df["geometry"] = from_wkb(df["geometry"].map(bytes).values)
            gdf = gpd.GeoDataFrame(df, geometry="geometry", crs="EPSG:4326")

            # Convert to GeoJSON FeatureCollection
            geo_json = gdf.__geo_interface__

            feature_count = len(geo_json["features"])
            return ResponseFELGeo(
                message=f"Found {feature_count} feature(s)",
                layer_name=_layer1.name,
                layer_uri=_layer1.uri,
                geo_json=geo_json,
            )

        except Exception as e:
            self.logger.error(f"Error executing DuckDB query: {e}", exc_info=True)
            return ResponseFELGeo(
                message=f"Error executing query: {str(e)}",
                layer_name=_layer1.name,
                layer_uri=_layer1.uri,
                geo_json=geo_json,
            )
