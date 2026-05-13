# -*- coding: utf-8 -*-

import os

import arcpy
from gait import KBManager


class SummTool:
    """Base class for summary tools (Summary Statistics and Summarize Within)."""

    def __init__(self):
        self._kb_manager = KBManager.load()

    def getParameterInfo(
            self,
    ):
        """Define the tool parameters."""
        # Parameter 0: KB Name dropdown
        kb_name = arcpy.Parameter(
            displayName="KB Name",
            name="kb_name",
            datatype="GPString",
            parameterType="Required",
            direction="Input"
        )
        kb_names = self._kb_manager.names
        kb_name.filter.type = "ValueList"
        kb_name.filter.list = kb_names
        if kb_names:
            kb_name.value = kb_names[0]

        # Parameter 1: Number of Examples
        num_examples = arcpy.Parameter(
            displayName="Number of Examples",
            name="num_examples",
            datatype="GPLong",
            parameterType="Required",
            direction="Input"
        )
        num_examples.value = 20

        # Parameter 2: Model Name
        model_name = arcpy.Parameter(
            displayName="Model Name",
            name="model_name",
            datatype="GPString",
            parameterType="Required",
            direction="Input"
        )
        model_name.value = os.environ.get("LLM_MODEL_NAME", "azure/gpt-4.1")

        # Parameter 3: Agent Parameters
        model_params = arcpy.Parameter(
            displayName="Model Parameters",
            name="model_params",
            datatype="GPValueTable",
            parameterType="Optional",
            direction="Input"
        )
        model_params.columns = [["GPString", "Name"], ["GPString", "Value"]]

        return [
            kb_name,
            num_examples,
            model_name,
            model_params,
        ]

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

    def postExecute(
            self,
            parameters,
    ):
        """This method takes place after outputs are processed and added to the display."""
        return
