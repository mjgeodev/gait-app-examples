# -*- coding: utf-8 -*-

import os
from typing import List

import arcpy


class SetDefinitionQuery:
    """
    Set or clear definition queries for layers based on OBJECTID range.

    This tool filters layers to display only a subset of features by applying
    a definition query based on OBJECTID values. Useful for working with large
    datasets by limiting display to a manageable range.
    """

    def __init__(
            self,
    ) -> None:
        """Initialize the Set Definition Query tool."""
        self.label = "02 - Set Definition Query"
        self.description = "Set or clear definition queries for layers based on OBJECTID range"
        self.canRunInBackground = True

    def getParameterInfo(
            self,
    ) -> List[arcpy.Parameter]:
        include_layer = arcpy.Parameter(
            displayName="Include Layer(s)",
            name="include_layer",
            datatype=["GPFeatureLayer", "GPMapServerLayer"],
            parameterType="Optional",
            direction="Input",
            multiValue=True
        )

        exclude_layer = arcpy.Parameter(
            displayName="Exclude Layer(s)",
            name="exclude_layer",
            datatype=["GPFeatureLayer", "GPMapServerLayer"],
            parameterType="Optional",
            direction="Input",
            multiValue=True
        )

        clear_queries = arcpy.Parameter(
            displayName="Clear Definition Queries",
            name="clear_queries",
            datatype="GPBoolean",
            parameterType="Optional",
            direction="Input"
        )
        clear_queries.value = False

        objectid_range = arcpy.Parameter(
            displayName="OBJECTID Range",
            name="objectid_range",
            datatype="GPLong",
            parameterType="Optional",
            direction="Input"
        )
        objectid_range.value = 20000

        use_dbms = arcpy.Parameter(
            displayName="Use DBMS",
            name="use_dbms",
            datatype="GPBoolean",
            parameterType="Optional",
            direction="Input"
        )
        use_dbms.value = False

        return [include_layer, exclude_layer, objectid_range, use_dbms, clear_queries]

    def isLicensed(
            self,
    ) -> bool:
        return True

    def updateParameters(
            self,
            parameters: List[arcpy.Parameter],
    ) -> None:
        return

    def updateMessages(
            self,
            parameters: List[arcpy.Parameter],
    ) -> None:
        return

    def execute(
            self,
            parameters: List[arcpy.Parameter],
            messages,
    ) -> None:
        arcpy.env.overwriteOutput = True
        arcpy.env.addOutputsToMap = False
        try:
            # Get parameter values
            include_text = parameters[0].valueAsText
            exclude_text = parameters[1].valueAsText
            objectid_range = parameters[2].value
            use_dbms = parameters[3].value
            clear_queries = parameters[4].value

            # Parse layer filters
            include_layers = (
                [_.replace("'", "") for _ in include_text.split(";")]
                if include_text else []
            )
            exclude_layers = (
                [_.replace("'", "") for _ in exclude_text.split(";")]
                if exclude_text else []
            )

            # Determine statistics function name
            stat_function = "DBMS_MIN" if use_dbms else "MIN"

            arcpy.AddMessage("=" * 60)
            arcpy.AddMessage("Set Definition Query Tool")
            arcpy.AddMessage("=" * 60)
            arcpy.AddMessage(f"Clear queries: {clear_queries}")
            arcpy.AddMessage(f"OBJECTID range: {objectid_range}")
            arcpy.AddMessage(f"Use DBMS: {use_dbms} ({stat_function})")

            # Get the current project and active map
            try:
                curr_proj = arcpy.mp.ArcGISProject("CURRENT")
                map_obj = curr_proj.activeMap
                layer_list = map_obj.listLayers()
            except Exception as e:
                arcpy.AddError(f"Failed to get layers from current project: {str(e)}")
                return

            # Collect layers to process
            layers_to_process = []
            for layer in layer_list:
                # Skip non-feature layers
                if layer.isGroupLayer or layer.isBasemapLayer or layer.isRasterLayer:
                    continue

                if layer.isBroken if hasattr(layer, "isBroken") else False:
                    continue

                if (not layer.isFeatureLayer or
                        not layer.supports("dataSource") or
                        not layer.supports("definitionQuery")):
                    continue

                # Use longName for matching, handle both longName and name
                layer_name = layer.longName if hasattr(layer, "longName") else layer.name

                # Apply layer filters
                if exclude_layers and layer_name in exclude_layers:
                    continue

                if include_layers and layer_name not in include_layers:
                    continue

                layers_to_process.append((layer, layer_name))

            # Set up progressor
            arcpy.SetProgressor(
                "step",
                "Processing definition queries...",
                0,
                len(layers_to_process),
                1
            )

            try:
                layer_count = 0
                for layer, layer_name in layers_to_process:
                    arcpy.SetProgressorPosition()
                    if clear_queries:
                        layer.definitionQuery = ""
                        arcpy.AddMessage(f"  Cleared definition query for: {layer_name}")
                    else:
                        try:
                            desc = arcpy.Describe(layer)
                            prop = layer.connectionProperties
                            workspace_factory = prop.get("workspace_factory", "unk")
                            statistics_oper = "MIN" if workspace_factory == "File Geodatabase" else stat_function
                            out_table = os.path.join(
                                "memory",
                                "_statistics_"
                            )

                            # Get the min value for OID using specified statistics function
                            arcpy.analysis.Statistics(
                                in_table=layer,
                                out_table=out_table,
                                statistics_fields=f"{desc.OIDFieldName} {statistics_oper}",
                                case_field=None,
                                concatenation_separator="",
                            )

                            # Build field name based on statistics function used
                            min_field_name = f"{statistics_oper}_{desc.OIDFieldName}"
                            with arcpy.da.SearchCursor(
                                    out_table,
                                    [min_field_name]
                            ) as sc:
                                (min_objectid,) = next(sc, (0,))
                                query_def = (
                                    f"{desc.OIDFieldName} BETWEEN {min_objectid} "
                                    f"and {min_objectid + objectid_range}"
                                )
                                layer.definitionQuery = query_def
                                arcpy.AddMessage(
                                    f"  Updated definition query for: {layer_name}"
                                )
                                arcpy.AddMessage(f"    Query: {query_def}")

                            arcpy.management.Delete(out_table)
                        except Exception as e:
                            arcpy.AddWarning(
                                f"Error processing layer {layer_name}: {str(e)}"
                            )

                    layer_count += 1
            finally:
                arcpy.ResetProgressor()

            arcpy.AddMessage("=" * 60)
            arcpy.AddMessage(f"Successfully processed {layer_count} layer(s)")
            arcpy.AddMessage("=" * 60)

        except Exception as e:
            arcpy.AddError(f"Error executing Set Definition Query tool: {str(e)}")

    def postExecute(
            self,
            parameters: List[arcpy.Parameter],
    ) -> None:
        return
