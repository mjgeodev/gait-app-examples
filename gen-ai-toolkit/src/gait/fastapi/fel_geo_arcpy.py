"""ArcPy implementation of FELGeo for extracting GeoJSON features from ArcGIS layers."""
from __future__ import annotations

import logging
from typing import Any, Optional, Self

from .fel_geo import FELGeo
from .response_fel_geo import ResponseFELGeo
from ..fel import Layers, Column
from ..utils import generate_small_uuid, get_overlap_type, get_search_distance


class FELGeoArcpy(FELGeo):
    """ArcPy-based implementation for FEL Geo queries.

    This class uses ArcGIS Python (arcpy) to execute spatial queries
    and extract geographic data as GeoJSON FeatureCollection from feature layers.
    """

    def __init__(
            self,
            layers: Layers,
            logger: Optional[logging.Logger] = None,
    ) -> None:
        """Initialize FELGeoArcpy instance.

        :param layers: Reference to Layers instance.
        :type layers: Layers
        :param logger: Optional logger instance for logging operations
        :type logger: Optional[logging.Logger]
        """
        self.arcpy = None
        self.layers = layers
        self.logger = logger or logging.getLogger(__name__)

    def __enter__(
            self,
    ) -> Self:
        """Enter the context manager (synchronous mode).

        Lazily imports arcpy when entering the context.

        :return: Self instance with arcpy loaded
        :rtype: FELGeoArcpy
        """
        import arcpy

        self.arcpy = arcpy
        return self

    async def __aenter__(
            self,
    ) -> Self:
        """Enter the async context manager (asynchronous mode).

        Lazily imports arcpy when entering the async context.

        :return: Self instance with arcpy loaded
        :rtype: FELGeoArcpy
        """
        return self.__enter__()

    def _extract_geo_from_layer(
            self,
            feature_layer: Any,
            layer_name: str,
            layer_uri: str,
    ) -> ResponseFELGeo:
        """Extract GeoJSON features from a feature layer.

        Iterates through features in the layer and converts them to GeoJSON
        FeatureCollection format using ArcPy's SearchCursor.

        :param feature_layer: The ArcPy FeatureLayer object to process
        :type feature_layer: Any
        :param layer_name: The human-readable name of the layer
        :type layer_name: str
        :param layer_uri: The original layer URI
        :type layer_uri: str
        :return: Response containing GeoJSON FeatureCollection and metadata
        :rtype: ResponseFELGeo
        """
        # Initialize GeoJSON FeatureCollection
        features = []
        geo_json = {
            "type": "FeatureCollection",
            "features": features,
        }

        try:
            def _value_to_domain(
                    value: Any,
                    column: Column,
            ):
                if column.has_domain:
                    return column.keyval.get(str(value), value)
                return value

            layer = next((_ for _ in self.layers if _.name == layer_name), None)
            if layer is None:
                self.logger.warning(f"Layer {layer_name} does not exist!")
                return ResponseFELGeo(
                    message=f"Layer {layer_name} does not exist!",
                    layer_name=layer_name,
                    layer_uri=layer_uri,
                    geo_json=geo_json,
                )

            column_names = layer.column_names
            search_names = column_names + ["SHAPE@"]
            sp_ref = self.arcpy.SpatialReference(4326)
            with self.arcpy.da.SearchCursor(feature_layer, search_names, spatial_reference=sp_ref) as cursor:
                for row in cursor:
                    # The last element is geometry, the rest are field values
                    geometry = row[-1]
                    if geometry is None:
                        continue

                    # Extract properties from columns using domain mapping
                    properties = {
                        column_names[i]: _value_to_domain(row[i], column)
                        for i, column in enumerate(layer.columns)
                    }

                    # Convert geometry to GeoJSON format
                    feature = {
                        "type": "Feature",
                        "properties": properties,
                        "geometry": geometry.__geo_interface__
                    }
                    features.append(feature)

            feature_count = len(features)
            return ResponseFELGeo(
                message=f"Found {feature_count} feature(s)",
                layer_name=layer_name,
                layer_uri=layer_uri,
                geo_json=geo_json
            )
        except Exception as e:
            self.logger.error(f"Error extracting GeoJSON from {layer_name}: {e}", exc_info=True)
            return ResponseFELGeo(
                message=f"Error extracting GeoJSON: {str(e)}",
                layer_name=layer_name,
                layer_uri=layer_uri,
                geo_json=geo_json,
            )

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
        if self.arcpy is None:
            raise RuntimeError("arcpy not loaded. Use 'with FELGeoArcpy() as fel:' context manager.")

        # Get the name of the layer from the URI.
        layer_name = next((_.name for _ in self.layers if _.uri == layer1), layer1)

        # Create feature layer from primary layer
        self.logger.info(f"Make Feature Layer::{layer1}")
        if where1:
            self.logger.info(f"Attribute Filter::{where1}")
        lhs_uuid = "LHS" + generate_small_uuid()
        lhs = self.arcpy.management.MakeFeatureLayer(
            layer1,
            lhs_uuid,
            where1 or "1=1"
        )
        try:
            if layer2:
                # Two-layer spatial relationship query
                self.logger.info(f"Make Feature Layer::{layer2}")
                if where2:
                    self.logger.info(f"Attribute Filter::{where2}")
                rhs_uuid = "RHS" + generate_small_uuid()
                rhs = self.arcpy.management.MakeFeatureLayer(
                    layer2,
                    rhs_uuid,
                    where2 or "1=1"
                )
                try:
                    invert, overlap_type = get_overlap_type(relation)
                    search_distance = get_search_distance(distance, unit)
                    self.logger.info(f"{overlap_type} {search_distance}")
                    self.arcpy.management.SelectLayerByLocation(
                        lhs,
                        overlap_type,
                        rhs,
                        search_distance,
                        "NEW_SELECTION",
                        invert,
                    )
                    return self._extract_geo_from_layer(lhs, layer_name, layer1)
                finally:
                    self.arcpy.management.Delete(rhs)
            else:
                # Single-layer query with WHERE clause only
                return self._extract_geo_from_layer(lhs, layer_name, layer1)
        finally:
            self.arcpy.management.Delete(lhs)
