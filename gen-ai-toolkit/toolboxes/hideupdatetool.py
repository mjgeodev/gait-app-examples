# -*- coding: utf-8 -*-

import json
import os
import re
from contextlib import suppress

import arcpy


class HideUpdateTool:
    def __init__(
            self,
    ) -> None:
        """Define the Hide and Update tool for managing field properties."""
        self.label = "01 - Hide and Update Fields"
        self.description = "Hide fields and update aliases for feature layers"
        self.canRunInBackground = True
        self.exclude_patterns = []
        self.alias_patterns = []

    def getParameterInfo(
            self,
    ):
        """Define the tool parameters."""
        # Try to load previous parameters from JSON file
        params_from_file = {}
        with suppress(Exception):
            curr_proj = arcpy.mp.ArcGISProject("CURRENT")
            json_file = os.path.join(curr_proj.homeFolder, "HideUpdateTool.json")
            with open(json_file, mode="r", encoding="utf-8") as f:
                params_from_file = json.load(f)

        # Parameter 0: Include Layer(s)
        include_layer = arcpy.Parameter(
            displayName="Include Layer(s)",
            name="include_layer",
            datatype=["GPFeatureLayer", "GPMapServerLayer"],
            parameterType="Optional",
            direction="Input",
            multiValue=True
        )
        if "include_layers" in params_from_file:
            include_layer.value = params_from_file["include_layers"]

        # Parameter 1: Exclude Layer(s)
        exclude_layer = arcpy.Parameter(
            displayName="Exclude Layer(s)",
            name="exclude_layer",
            datatype=["GPFeatureLayer", "GPMapServerLayer"],
            parameterType="Optional",
            direction="Input",
            multiValue=True
        )
        if "exclude_layers" in params_from_file:
            exclude_layer.value = params_from_file["exclude_layers"]

        # Parameter 2: Exclude Field Patterns (regex)
        exclude_fields = arcpy.Parameter(
            displayName="Exclude Field Patterns",
            name="exclude_fields",
            datatype="GPString",
            parameterType="Optional",
            direction="Input",
            multiValue=True
        )
        if "exclude_fields" in params_from_file:
            exclude_fields.value = params_from_file["exclude_fields"]

        # Parameter 3: Field Alias Updates (pattern -> new alias)
        alias_fields = arcpy.Parameter(
            displayName="Field Alias Updates",
            name="alias_fields",
            datatype="GPValueTable",
            parameterType="Optional",
            direction="Input"
        )
        # Define the structure of the table (2 columns, both strings)
        alias_fields.columns = [
            ["GPString", "Field Pattern"],
            ["GPString", "New Alias"]
        ]
        if "field_aliases" in params_from_file:
            alias_fields.value = params_from_file["field_aliases"]

        return [include_layer, exclude_layer, exclude_fields, alias_fields]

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

    def _set_exclude_patterns(
            self,
            patterns,
    ):
        """Set regex patterns for excluding fields."""
        self.exclude_patterns = []
        if patterns:
            if isinstance(patterns, list):
                for pattern in patterns:
                    if pattern:
                        try:
                            self.exclude_patterns.append(re.compile(pattern, re.IGNORECASE))
                        except re.error as e:
                            arcpy.AddWarning(f"Invalid regex pattern '{pattern}': {e}")
            elif hasattr(patterns, "rowCount"):
                for row in range(patterns.rowCount):
                    pattern = patterns.getValue(row, 0)
                    if pattern:
                        try:
                            self.exclude_patterns.append(re.compile(pattern, re.IGNORECASE))
                        except re.error as e:
                            arcpy.AddWarning(f"Invalid regex pattern '{pattern}': {e}")
            else:
                arcpy.AddWarning(f"Unsupported exclude patterns type: {type(patterns)}")

    def _set_alias_patterns(
            self,
            value_table,
    ):
        """Set regex patterns and replacements for field aliases."""
        self.alias_patterns = []
        if value_table:
            if hasattr(value_table, "rowCount"):
                for row in range(value_table.rowCount):
                    key = value_table.getValue(row, 0)
                    val = value_table.getValue(row, 1)
                    if key and val:
                        try:
                            self.alias_patterns.append((re.compile(key, re.IGNORECASE), val))
                        except re.error as e:
                            arcpy.AddWarning(f"Invalid regex pattern '{key}': {e}")
            elif isinstance(value_table, list):
                for key, val in value_table:
                    if key and val:
                        try:
                            self.alias_patterns.append((re.compile(key, re.IGNORECASE), val))
                        except re.error as e:
                            arcpy.AddWarning(f"Invalid regex pattern '{key}': {e}")
            else:
                arcpy.AddWarning(f"Unsupported alias patterns type: {type(value_table)}")

    def _is_excluded(
            self,
            layer_name,
            field_name,
    ):
        """Check if a field should be excluded based on patterns."""
        full_name = f"{layer_name}.{field_name}"
        for pattern in self.exclude_patterns:
            if pattern.match(full_name):
                return True
        return False

    def _get_alias(
            self,
            layer_name,
            field_name,
    ):
        """Get the new alias for a field using pattern matching."""
        full_name = f"{layer_name}.{field_name}"
        for pattern, new_alias in self.alias_patterns:
            if pattern.match(full_name):
                new_alias = pattern.sub(new_alias, full_name).title()
                arcpy.AddMessage(f"Updating alias for '{full_name}' to '{new_alias}'")
                return new_alias
        return None

    def _process_layer(
            self,
            layer,
            layer_name,
    ):
        """Process a single layer to hide and update fields."""
        arcpy.AddMessage(f"Processing layer: {layer_name}")

        try:
            desc = arcpy.Describe(layer)
            name_type = {_.name: _.type.lower() for _ in desc.fields}
            layer_cim = layer.getDefinition("V3")

            # Fields that should always be visible
            oid_field = desc.OIDFieldName
            shp_field = desc.shapeFieldName

            # Fields that should always be hidden
            exclude_fields = {
                desc.areaFieldName.lower() if desc.areaFieldName else "",
                desc.lengthFieldName.lower() if desc.lengthFieldName else "",
                desc.globalIDFieldName.lower() if desc.globalIDFieldName else "",
            }

            field_count = 0
            field_count_hidden = 0
            field_count_updated = 0

            for field_desc in layer_cim.featureTable.fieldDescriptions:
                field_count += 1
                field_name = field_desc.fieldName
                if name_type.get(field_desc.fieldName) in ("guid", "xml", "raster", "blob"):
                    field_desc.visible = False
                    field_count_hidden += 1
                    continue

                # Always keep OID, shape and subtype visible
                if (field_name == oid_field
                        or field_name == shp_field
                        or field_name.lower() == desc.subtypeFieldName.lower()
                ):
                    field_desc.visible = True
                    continue

                # Always hide system fields
                if field_name.lower() in exclude_fields:
                    field_desc.visible = False
                    field_count_hidden += 1
                    continue

                if not field_desc.visible:
                    continue

                # Check if the field matches an exclude pattern
                if self._is_excluded(layer_name, field_name):
                    field_desc.visible = False
                    arcpy.AddMessage(f" Hide {field_name}")
                    field_count_hidden += 1
                    continue

                # Check if the field matches an alias pattern
                new_alias = self._get_alias(layer_name, field_name)
                if new_alias:
                    field_desc.alias = new_alias.replace("_", " ").title()
                    field_desc.visible = True
                    field_count_updated += 1

            # Apply changes
            layer.setDefinition(layer_cim)
            arcpy.AddMessage(f"Hidden {field_count_hidden} field(s), updated {field_count_updated} aliase(s)")
            if field_count == field_count_hidden:
                arcpy.AddWarning(f"Enabling CIM on {layer_name} by turning on/off the {oid_field} field.")

        except Exception as e:
            arcpy.AddWarning(f"Error processing layer {layer_name}: {str(e)}")

    def execute(
            self,
            parameters,
            messages,
    ):
        """Execute the hide and update fields operation."""
        try:
            # Get parameter values
            include_text = parameters[0].valueAsText
            exclude_text = parameters[1].valueAsText
            exclude_fields_param = parameters[2].value
            alias_fields_param = parameters[3].value

            # Parse layer filters
            include_layers = [_.replace("'", "") for _ in include_text.split(";")] if include_text else []
            exclude_layers = [_.replace("'", "") for _ in exclude_text.split(";")] if exclude_text else []

            # Set up pattern matching
            self._set_exclude_patterns(exclude_fields_param)
            self._set_alias_patterns(alias_fields_param)

            # Get the current project and active map
            curr_proj = arcpy.mp.ArcGISProject("CURRENT")
            map_obj = curr_proj.activeMap
            layer_list = map_obj.listLayers()

            # Process each layer
            layer_count = 0
            for layer in layer_list:
                # Skip non-feature layers
                if layer.isGroupLayer or layer.isBasemapLayer or layer.isRasterLayer:
                    continue

                if layer.isBroken if hasattr(layer, "isBroken") else False:
                    continue

                if not layer.isFeatureLayer:
                    continue

                if not layer.supports("dataSource"):
                    continue

                # Use longName for matching, but handle both longName and name
                layer_name = layer.longName if hasattr(layer, "longName") else layer.name

                # Apply layer filters
                if exclude_layers and layer_name in exclude_layers:
                    arcpy.AddMessage(f"Skipping excluded layer: {layer_name}")
                    continue

                if include_layers and layer_name not in include_layers:
                    arcpy.AddMessage(f"Skipping layer not in include list: {layer_name}")
                    continue

                # Process the layer
                self._process_layer(layer, layer_name)
                layer_count += 1

                if arcpy.env.isCancelled:
                    break

            # Save parameters to JSON file
            try:

                # Prepare parameters data
                params_data = {
                    "include_layers": include_layers,
                    "exclude_layers": exclude_layers,
                    "exclude_fields": [p.pattern for p in self.exclude_patterns],
                    "field_aliases": [[p[0].pattern, p[1]] for p in self.alias_patterns]
                }

                # Save to JSON file
                json_file = os.path.join(curr_proj.homeFolder, "HideUpdateTool.json")
                with open(json_file, mode="w", encoding="utf-8") as f:
                    json.dump(params_data, f, indent=2, ensure_ascii=False)
                arcpy.AddMessage(f"Saved parameters to {json_file}")
            except Exception as e:
                arcpy.AddWarning(f"Error saving parameters to JSON: {str(e)}")

            arcpy.AddMessage(f"Successfully processed {layer_count} layer(s)")

        except Exception as e:
            arcpy.AddError(f"Error executing Hide and Update Fields tool: {str(e)}")

    def postExecute(
            self,
            parameters,
    ):
        """This method takes place after outputs are processed and added to the display."""
        return
