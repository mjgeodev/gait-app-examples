from __future__ import annotations

import logging
import os
from contextlib import ExitStack

from ..dialog import Dialog
from ..fel import Layers
from ..flow import Node
from ..observer import Observer
from ..scratchpad import Scratchpad
from ..utils import generate_small_uuid


class SummarizeWithinArcpy(Node):
    """Node that executes summarize within using ArcGIS Pro's arcpy module.

    Results (column headers and data rows) are stored in the scratchpad for
    later processing. If an error occurs during execution, an error
    message is stored in the scratchpad and empty data is returned.
    """

    def __init__(
            self,
            layers_path: str,
            **kwargs,
    ) -> None:
        """Initialize with layer configuration.

        :param layers_path: Path to the FEL layers configuration.
        :param kwargs: Additional arguments are passed to the parent Node class.
        """
        super().__init__()
        self.logger = logging.getLogger(__name__)
        self.layers_path = layers_path

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Execute 'summarize within' using ArcGIS Pro arcpy tools.

        :param scratchpad: Session state containing SummarizeWithinModel configuration.
        :param observer: Callback handler for message events.
        :param dialog: An optional Dialog instance.
        :return: Default node action to continue flow execution.
        """
        import arcpy

        try:
            summ_within = scratchpad.summ_within
            layers = Layers.load_cache(self.layers_path)

            with ExitStack() as stack:

                # Create in_polygons layer
                layer1 = layers.find_layer(summ_within.layer1)
                in_layer1 = layer1.uri if layer1 else summ_within.layer1
                in_polygons = "out" + generate_small_uuid()
                arcpy.management.MakeFeatureLayer(
                    in_features=in_layer1,
                    out_layer=in_polygons,
                    where_clause=summ_within.where1 or "1=1"
                )
                stack.callback(arcpy.Delete_management, in_polygons)

                # Create in_sum_features layer
                layer2 = layers.find_layer(summ_within.layer2)
                in_layer2 = layer2.uri if layer2 else summ_within.layer2
                in_sum_features = "out" + generate_small_uuid()
                arcpy.management.MakeFeatureLayer(
                    in_features=in_layer2,
                    out_layer=in_sum_features,
                    where_clause=summ_within.where2 or "1=1"
                )
                stack.callback(arcpy.Delete_management, in_sum_features)

                # Execute SummarizeWithin analysis
                sum_fields = [
                    [fs.field, fs.statistic]
                    for fs in summ_within.field_statistics
                ]
                out_feature_class = os.path.join("memory", "out" + generate_small_uuid())
                arcpy.analysis.SummarizeWithin(
                    in_polygons=in_polygons,
                    in_sum_features=in_sum_features,
                    keep_all_polygons="KEEP_ALL",
                    out_feature_class=out_feature_class,
                    sum_fields=sum_fields,
                )
                stack.callback(arcpy.Delete_management, out_feature_class)

                # Extract results
                head = [f.name
                        for f in arcpy.ListFields(out_feature_class)
                        if f.name.upper() not in ("OBJECTID", "SHAPE")
                        ]
                with arcpy.da.SearchCursor(out_feature_class, head) as cursor:
                    body = [row for row in cursor]

                scratchpad.message = f"Found {len(body)} feature(s)"
                scratchpad.head = head
                scratchpad.body = body

        except Exception as e:
            self.logger.error("Cannot get summarize within", exc_info=True)
            scratchpad.message = f"Cannot get summarize within: {e}"
            scratchpad.head = []
            scratchpad.body = []

        return Node.DEFAULT
