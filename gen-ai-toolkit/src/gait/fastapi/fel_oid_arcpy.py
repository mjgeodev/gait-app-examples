"""ArcPy implementation of FELOID for extracting Object IDs from ArcGIS layers."""
from __future__ import annotations

import logging
from typing import Any, Optional

from .fel_oid import FELOID
from .response_fel_oid import ResponseFELOID
from ..fel import Layers
from ..utils import generate_small_uuid, get_overlap_type, get_search_distance


class FELOIDArcpy(FELOID):
    """ArcPy-based implementation for FEL OID queries.

    This class uses ArcGIS Python (arcpy) to execute spatial queries
    and extract Object IDs from feature layers.
    """

    def __init__(
            self,
            layers: Layers,
            logger: Optional[logging.Logger] = None,
    ):
        """Initialize FELOIDArcpy instance.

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
    ):
        """Enter the context manager (synchronous mode).

        Lazily imports arcpy when entering the context.

        :return: Self instance with arcpy loaded
        :rtype: FELOIDArcpy
        """
        import arcpy

        self.arcpy = arcpy
        return self

    async def __aenter__(
            self,
    ):
        """Enter the async context manager (asynchronous mode).

        Lazily imports arcpy when entering the async context.

        :return: Self instance with arcpy loaded
        :rtype: FELOIDArcpy
        """
        return self.__enter__()

    def _get_oid_field(
            self,
            layer: str,
    ) -> str:
        """Get the OID field name for an ArcGIS layer.

        Retrieves the Object ID field name from the layer's description.
        Defaults to 'OBJECTID' if the field cannot be determined.

        :param layer: The ArcGIS layer URI or path to query
        :type layer: str
        :return: The OID field name
        :rtype: str
        """
        try:
            desc = self.arcpy.Describe(layer)
            return desc.OIDFieldName
        except Exception as e:
            self.logger.error(f"Cannot get OIDFieldName from Describe {layer}: {e}", exc_info=True)
            return "OBJECTID"

    def _extract_oids_from_layer(
            self,
            feature_layer: Any,
            layer_name: str,
            layer_uri: str,
            oid_field: str,
    ) -> ResponseFELOID:
        """Extract OID values from a feature layer.

        Iterates through features in the layer and collects their Object IDs
        using ArcPy's SearchCursor.

        :param feature_layer: The ArcPy FeatureLayer object to process
        :type feature_layer: Any
        :param layer_name: The human-readable name of the layer
        :type layer_name: str
        :param layer_uri: The original layer URI
        :type layer_uri: str
        :param oid_field: The OID field name for this layer
        :type oid_field: str
        :return: Response containing OID list and metadata
        :rtype: ResponseFELOID
        """
        try:
            oid_list = [row0 for row0, in self.arcpy.da.SearchCursor(feature_layer, "OID@")]
            return ResponseFELOID(
                message=f"Found {len(oid_list)} feature(s)",
                layer_name=layer_name,
                layer_uri=layer_uri,
                oid_field=oid_field,
                oid_list=oid_list,
            )
        except Exception as e:
            self.logger.error(f"Error extracting OIDs from {layer_name}: {e}", exc_info=True)
            return ResponseFELOID(
                message=f"Error extracting OIDs: {str(e)}",
                layer_name=layer_name,
                layer_uri=layer_uri,
                oid_field=oid_field,
                oid_list=[],
            )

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
        """Extract Object IDs from FEL query results (synchronous).

        Executes a FEL (Find Existing Location) query and returns a list of
        Object IDs for matched features in the primary layer.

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
        :return: Response containing OID list and layer metadata
        :rtype: ResponseFELOID
        """
        if self.arcpy is None:
            raise RuntimeError("arcpy not loaded. Use 'with FELOIDArcpy() as fel:' context manager.")

        # Get OID field name
        oid_field = self._get_oid_field(layer1)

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
                    invert, spatial_relation = get_overlap_type(relation)
                    distance_unit = get_search_distance(distance, unit)
                    self.logger.info(f"{spatial_relation} {distance_unit}")
                    self.arcpy.management.SelectLayerByLocation(
                        lhs,
                        spatial_relation,
                        rhs,
                        distance_unit,
                        "NEW_SELECTION",
                        invert,
                    )
                    return self._extract_oids_from_layer(lhs, layer_name, layer1, oid_field)
                finally:
                    self.arcpy.management.Delete(rhs)
            else:
                # Single-layer query with WHERE clause only
                return self._extract_oids_from_layer(lhs, layer_name, layer1, oid_field)
        finally:
            self.arcpy.management.Delete(lhs)
