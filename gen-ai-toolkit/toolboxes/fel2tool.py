# -*- coding: utf-8 -*-

import arcpy
from feltoolbase import FELToolBase
from gait import FEL2, TextMeta


class FEL2Tool(FELToolBase):
    fel_dir = "FEL2"

    def __init__(self):
        super().__init__()
        self.label = "12 - Add FEL2 Item"
        self.description = (
            "Tool for creating FEL2 instances with spatial relationship queries"
        )

    def getParameterInfo(self):
        text = arcpy.Parameter(
            name="text",
            displayName="Text",
            direction="Input",
            datatype="GPString",
            parameterType="Required",
        )

        layer1 = arcpy.Parameter(
            name="layer1",
            displayName="Layer1",
            direction="Input",
            datatype="GPFeatureLayer",
            parameterType="Required",
        )

        where1 = arcpy.Parameter(
            name="where1",
            displayName="Where1",
            direction="Input",
            datatype="GPSQLExpression",
            parameterType="Optional",
        )
        where1.parameterDependencies = [layer1.name]

        layer2 = arcpy.Parameter(
            name="layer2",
            displayName="Layer2",
            direction="Input",
            datatype="GPFeatureLayer",
            parameterType="Required",
        )

        where2 = arcpy.Parameter(
            name="where2",
            displayName="Where2",
            direction="Input",
            datatype="GPSQLExpression",
            parameterType="Optional",
        )
        where2.parameterDependencies = [layer2.name]

        relation = arcpy.Parameter(
            name="relation",
            displayName="Spatial Relation",
            direction="Input",
            datatype="GPString",
            parameterType="Required",
        )
        relation.filter.type = "ValueList"
        relation.filter.list = [
            "intersects",
            "contains",
            "within",
            "withinDistance",
        ]
        relation.value = "intersects"

        distance = arcpy.Parameter(
            name="distance",
            displayName="Distance",
            direction="Input",
            datatype="GPLinearUnit",
            parameterType="Optional",
        )

        kb_name = arcpy.Parameter(
            name="kb_name",
            displayName="KB Name",
            direction="Input",
            datatype="GPString",
            parameterType="Required",
        )
        kb_names = self._kb_manager.names
        kb_name.filter.type = "ValueList"
        kb_name.filter.list = kb_names
        if kb_names:
            kb_name.value = kb_names[0]

        return [text, layer1, where1, layer2, where2, relation, distance, kb_name]

    def _create_entry(self, parameters) -> TextMeta:
        dist_unit = parameters[6].valueAsText or ""
        if dist_unit:
            parts = dist_unit.split(" ")
            if len(parts) == 2:
                dist = float(parts[0])
                unit = parts[1]
            else:
                dist = 0.0
                unit = ""
        else:
            dist = 0.0
            unit = ""

        return TextMeta(
            text=parameters[0].valueAsText,
            meta=FEL2(
                layer1=parameters[1].valueAsText,
                where1=parameters[2].valueAsText or "",
                layer2=parameters[3].valueAsText,
                where2=parameters[4].valueAsText or "",
                relation=parameters[5].valueAsText,
                distance=dist,
                unit=unit,
            ),
        )

    def _log_entry(self, parameters) -> None:
        arcpy.AddMessage(
            f"Layer1: {parameters[1].valueAsText}, Layer2: {parameters[3].valueAsText}"
        )
        arcpy.AddMessage(
            f"Relation: {parameters[5].valueAsText}, Distance: {parameters[6].valueAsText or ''}"
        )
