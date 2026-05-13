# -*- coding: utf-8 -*-

import arcpy
from felembeddings import generate_embeddings
from gait import KBManager


class FELUpdate:
    def __init__(
            self,
    ):
        self.label = "13 - Update Existing Locations"
        self.description = "Update Existing Locations"
        self._kb_manager = KBManager.load()

    def getParameterInfo(
            self,
    ):
        kb_name = arcpy.Parameter(
            name="kb_name",
            displayName="KB Name",
            direction="Input",
            datatype="GPString",
            parameterType="Required")
        kb_names = self._kb_manager.names
        kb_name.filter.type = "ValueList"
        kb_name.filter.list = kb_names
        if kb_names:
            kb_name.value = kb_names[0]

        return [
            kb_name,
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
            _,
    ):
        kb_name = parameters[0].valueAsText
        kb_path = self._kb_manager.get_entry(kb_name).kb_path
        generate_embeddings(kb_path)

    def postExecute(
            self,
            parameters,
    ):
        return
