# -*- coding: utf-8 -*-

import os
from contextlib import suppress

import arcpy
from gait import LayerNameCode, LayerSubtypes, NameCode


class CreateSubtypes:
    def __init__(
            self,
    ) -> None:
        """Define the Create Subtypes tool for extracting subtype information."""
        self.label = "Create Subtypes"
        self.description = "Extract subtype information from layers and create Subtypes.json file"
        self.canRunInBackground = True

    def getParameterInfo(
            self,
    ):
        """Define the tool parameters."""
        # Parameter 0: Include Layer(s)
        include_layer = arcpy.Parameter(
            displayName="Include Layer(s)",
            name="include_layer",
            datatype=["GPFeatureLayer", "GPMapServerLayer"],
            parameterType="Optional",
            direction="Input",
            multiValue=True
        )

        # Parameter 1: Exclude Layer(s)
        exclude_layer = arcpy.Parameter(
            displayName="Exclude Layer(s)",
            name="exclude_layer",
            datatype=["GPFeatureLayer", "GPMapServerLayer"],
            parameterType="Optional",
            direction="Input",
            multiValue=True
        )

        # Parameter 2: Output Path
        output_path = arcpy.Parameter(
            displayName="Output Path",
            name="output_path",
            datatype="GPString",
            parameterType="Optional",
            direction="Input"
        )
        # Set default value
        with suppress(Exception):
            curr_proj = arcpy.mp.ArcGISProject("CURRENT")
            output_path.value = os.path.join(curr_proj.homeFolder, "Subtypes.json")

        return [include_layer, exclude_layer, output_path]

    def isLicensed(
            self,
    ):
        """Set whether the tool is licensed to execute."""
        return True

    def updateParameters(
            self,
            parameters,
    ):
        """Modify the values and properties of parameters before internal validation."""
        return

    def updateMessages(
            self,
            parameters,
    ):
        """Modify the messages created by internal validation for each tool parameter."""
        return

    def _describe(
            self,
            layer,
    ):
        """Describe a layer and extract subtype information.

        Returns LayerNameCode if layer has subtypes, None otherwise.
        """
        name_code_list = []
        layer_name = layer.longName if hasattr(layer, "longName") else layer.name

        desc = arcpy.Describe(layer)
        field_name = desc.subtypeFieldName

        if field_name:
            subtypes = arcpy.da.ListSubtypes(desc.catalogPath)
            for code, info in subtypes.items():
                name = info["Name"]
                name = name.replace("/", " or ").replace("  ", " ").title()
                name_code = NameCode(name=name, code=code)
                name_code_list.append(name_code)

        return (
            LayerNameCode(layer=layer_name, field=field_name, name_code=name_code_list)
            if name_code_list
            else None
        )

    def execute(
            self,
            parameters,
            messages,
    ):
        """Execute the create subtypes operation."""
        try:
            # Get the current project once at the start
            curr_proj = arcpy.mp.ArcGISProject("CURRENT")

            # Get parameter values
            include_text = parameters[0].valueAsText
            exclude_text = parameters[1].valueAsText
            output_path = parameters[2].valueAsText

            # Parse layer filters
            include_layers = [_.replace("'", "") for _ in include_text.split(";")] if include_text else []
            exclude_layers = [_.replace("'", "") for _ in exclude_text.split(";")] if exclude_text else []

            # Use default if not provided
            if not output_path:
                output_path = os.path.join(curr_proj.homeFolder, "Subtypes.json")

            arcpy.AddMessage("=" * 60)
            arcpy.AddMessage("Create Subtypes Tool")
            arcpy.AddMessage("=" * 60)
            arcpy.AddMessage(f"Output path: {output_path}")

            # Get the active map and layers
            try:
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

                if not layer.supports("dataSource"):
                    continue

                # Use longName for matching
                layer_name = layer.longName if hasattr(layer, "longName") else layer.name

                # Apply layer filters
                if exclude_layers and layer_name in exclude_layers:
                    continue

                if include_layers and layer_name not in include_layers:
                    continue

                layers_to_process.append((layer, layer_name))

            # Set up progressor
            arcpy.SetProgressor("step", "Creating subtypes...", 0, len(layers_to_process), 1)

            try:
                layer_name_code_list = []
                for layer, layer_name in layers_to_process:
                    arcpy.AddMessage(f"Processing layer: {layer_name}")

                    layer_name_code = self._describe(layer)
                    if layer_name_code:
                        layer_name_code_list.append(layer_name_code)
                        arcpy.AddMessage(f"  Found {len(layer_name_code.name_code)} subtype(s)")
                    else:
                        arcpy.AddMessage(f"  No subtypes found")

                    arcpy.SetProgressorPosition()

                # Create and dump LayerSubtypes
                layer_subtypes = LayerSubtypes(layer_name_code=layer_name_code_list)
                layer_subtypes.dump(output_path)

                arcpy.AddMessage("=" * 60)
                arcpy.AddMessage(f"Successfully created {output_path}")
                arcpy.AddMessage(f"Total layers with subtypes: {len(layer_name_code_list)}")
                arcpy.AddMessage("=" * 60)

            finally:
                arcpy.ResetProgressor()

        except Exception as e:
            arcpy.AddError(f"Error executing Create Subtypes tool: {str(e)}")

    def postExecute(
            self,
            parameters,
    ):
        """This method takes place after outputs are processed and added to the display."""
        return
