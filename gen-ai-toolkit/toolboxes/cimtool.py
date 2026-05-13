# -*- coding: utf-8 -*-

import arcpy


class CIMTool:
    def __init__(
            self,
    ):
        self.label = "Enable CIM on Layers"
        self.description = "Enable CIM on Layers"

    def getParameterInfo(
            self,
    ):
        include_layer = arcpy.Parameter(
            displayName="Include Layer(s)",
            name="include_layer",
            datatype="GPFeatureLayer",
            parameterType="Optional",
            direction="Input",
            multiValue=True
        )

        exclude_layer = arcpy.Parameter(
            displayName="Exclude Layer(s)",
            name="exclude_layer",
            datatype="GPFeatureLayer",
            parameterType="Optional",
            direction="Input",
            multiValue=True
        )

        return [
            include_layer,
            exclude_layer,
        ]

    def isLicensed(
            self,
    ):
        return True

    def updateParameters(
            self,
            parameters,
    ):
        return

    def updateMessages(
            self,
            parameters,
    ):
        return

    def execute(
            self,
            parameters,
            messages,
    ):
        arcpy.env.autoCancelling = False

        include_text = parameters[0].valueAsText
        exclude_text = parameters[1].valueAsText

        include_layers = include_text.split(";") if include_text else []
        exclude_layers = exclude_text.split(";") if exclude_text else []
        include_layers = [_.replace("'", "") for _ in include_layers]
        exclude_layers = [_.replace("'", "") for _ in exclude_layers]

        curr_proj = arcpy.mp.ArcGISProject("CURRENT")
        layer_list = curr_proj.activeMap.listLayers()
        arcpy.SetProgressor("step", "CIM...", 0, len(layer_list), 1)
        try:
            for pos, layer in enumerate(layer_list):
                arcpy.SetProgressorPosition(pos)
                if layer.isGroupLayer or layer.isBroken or layer.isBasemapLayer:
                    continue
                if exclude_layers and layer.longName in exclude_layers:
                    continue
                if include_layers and layer.longName not in include_layers:
                    continue
                if not layer.isFeatureLayer:
                    continue
                if arcpy.env.isCancelled:
                    break

                desc = arcpy.Describe(layer)
                layer_name = layer.longName
                arcpy.SetProgressorLabel(layer_name)
                try:
                    arcpy.management.AlterField(
                        in_table=layer_name,
                        field=desc.OIDFieldName,
                        clear_field_alias="CLEAR_ALIAS"
                    )
                except arcpy.ExecuteError as e:
                    arcpy.AddWarning(f"Skipping {layer_name} - {str(e)}")
        finally:
            arcpy.ResetProgressor()
