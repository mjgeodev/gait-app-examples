# -*- coding: utf-8 -*-

import arcpy
from feltoolbase import FELToolBase
from gait import FEL1, TextMeta


class FEL1Tool(FELToolBase):
    fel_dir = "FEL1"

    def __init__(self):
        super().__init__()
        self.label = "11 - Add FEL1 Item"
        self.description = "Add FEL1 Item"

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
            displayName="Layer",
            direction="Input",
            datatype="GPFeatureLayer",
            parameterType="Required",
        )

        where1 = arcpy.Parameter(
            name="where1",
            displayName="Where",
            direction="Input",
            datatype="GPSQLExpression",
            parameterType="Optional",
        )
        where1.parameterDependencies = [layer1.name]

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

        return [text, layer1, where1, kb_name]

    def _create_entry(self, parameters) -> TextMeta:
        return TextMeta(
            text=parameters[0].valueAsText,
            meta=FEL1(
                layer=parameters[1].valueAsText,
                where=parameters[2].valueAsText if parameters[2].valueAsText else "",
            ),
        )

    def _log_entry(self, parameters) -> None:
        arcpy.AddMessage(
            f"Layer: {parameters[1].valueAsText}, "
            f"Where: {parameters[2].valueAsText if parameters[2].valueAsText else ''}"
        )
