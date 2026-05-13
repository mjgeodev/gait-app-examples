# -*- coding: utf-8 -*-

import json
import os

import arcpy


class CredentialTool:
    def __init__(
            self,
    ):
        self.label = "Create Sample Credentials File"
        self.description = "Create Sample Credentials File"

    def getParameterInfo(
            self,
    ):
        cred_path = arcpy.Parameter(
            name="cred_path",
            displayName="Path",
            direction="Input",
            datatype="GPString",
            parameterType="Required",
        )
        curr_proj = arcpy.mp.ArcGISProject("CURRENT")
        cred_path.value = os.path.join(curr_proj.homeFolder, "gis_credentials.json")

        return [
            cred_path,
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
        cred_path = parameters[0].valueAsText
        doc = {
            "https://gisportal.com/server/rest/services/foobar/MapServer": {
                "portal_url": "https://myportal.com/portal",
                "username": "foobar",
                "password": "foobar-secret-password",
            },
        }
        with open(cred_path, mode="w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2, ensure_ascii=False)
        arcpy.AddWarning(f"Make sure to create the env var GIS_CREDENTIALS_PATH with the value {cred_path}")
