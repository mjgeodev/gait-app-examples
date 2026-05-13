# -*- coding: utf-8 -*-

import arcpy
from feltoolbase import FELToolBase
from gait import FEL0, TextMeta


class FEL0Tool(FELToolBase):
    fel_dir = "FEL0"

    def __init__(self):
        super().__init__()
        self.label = "10 - Add FEL0 Item"
        self.description = "Add FEL0 Item"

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
            displayName="Layer 1",
            direction="Input",
            datatype="GPFeatureLayer",
            parameterType="Required",
        )

        layer2 = arcpy.Parameter(
            name="layer2",
            displayName="Layer 2 (Optional)",
            direction="Input",
            datatype="GPFeatureLayer",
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

        return [text, layer1, layer2, kb_name]

    def _create_entry(self, parameters) -> TextMeta:
        return TextMeta(
            text=parameters[0].valueAsText,
            meta=FEL0(
                layer1=parameters[1].valueAsText,
                layer2=parameters[2].valueAsText if parameters[2].value else "",
            ),
        )

    def _log_entry(self, parameters) -> None:
        arcpy.AddMessage(
            f"Layer1: {parameters[1].valueAsText}, "
            f"Layer2: {parameters[2].valueAsText if parameters[2].value else ''}"
        )
