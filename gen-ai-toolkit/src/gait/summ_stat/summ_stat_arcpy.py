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


class SummStatArcpy(Node):
    """Node that executes summary statistics using ArcGIS Pro's arcpy module.

    SummStatArcpy processes a SummaryStatisticModel configuration and executes
    the corresponding summary statistics analysis using ArcGIS Pro's arcpy
    tools. It retrieves the layer URI from the Layers configuration, applies
    the WHERE clause filter, and computes the requested statistics.

    Results (column headers and data rows) are stored in the scratchpad for
    later processing. If an error occurs during execution, an error
    message is stored in the scratchpad and empty data is returned.
    """

    def __init__(
            self,
            layers_path: str,
            **kwargs,
    ) -> None:
        """Initialize SummStatArcpy with layer configuration.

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
        """Execute summary statistics using ArcGIS Pro arcpy tools.

        Retrieves the target layer from the layers configuration, creates a feature
        layer with optional WHERE clause filtering, executes the Statistics analysis
        tool with the specified field statistics and case fields, and extracts the
        results into scratchpad. On error, stores the error message and empty data.

        :param scratchpad: Session state containing SummaryStatisticModel configuration.
        :param observer: Callback handler for message events.
        :param dialog: An optional Dialog instance.
        :return: Default node action to continue flow execution.
        """
        import arcpy

        try:
            summ_stat = scratchpad.summ_stat
            layers = Layers.load_cache(self.layers_path)

            with ExitStack() as stack:
                # Create a feature layer with WHERE clause filtering
                layer = layers.find_layer(summ_stat.layer)
                in_features = layer.uri if layer else summ_stat.layer
                out_layer = "out" + generate_small_uuid()
                arcpy.management.MakeFeatureLayer(
                    in_features=in_features,
                    out_layer=out_layer,
                    where_clause=summ_stat.where or "1=1"
                )
                stack.callback(arcpy.Delete_management, out_layer)

                # Execute statistics analysis
                statistics_fields = [
                    [fs.field, fs.statistic]
                    for fs in summ_stat.field_statistics
                ]
                out_table = os.path.join("memory", "out" + generate_small_uuid())
                arcpy.analysis.Statistics(
                    in_table=out_layer,
                    out_table=out_table,
                    statistics_fields=statistics_fields,
                    case_field=summ_stat.case_field,
                    concatenation_separator=":",
                )
                stack.callback(arcpy.Delete_management, out_table)

                # Extract results
                head = [f.name
                        for f in arcpy.ListFields(out_table)
                        if f.name.upper() not in ("OBJECTID", "FREQUENCY")
                        ]
                with arcpy.da.SearchCursor(out_table, head) as cursor:
                    body = [row for row in cursor]

                scratchpad.message = f"Found {len(body)} feature(s)"
                scratchpad.head = head
                scratchpad.body = body

        except Exception as e:
            self.logger.error("Cannot get summary statistic", exc_info=True)
            scratchpad.message = f"Cannot get summary statistic: {e}"
            scratchpad.head = []
            scratchpad.body = []

        return Node.DEFAULT
