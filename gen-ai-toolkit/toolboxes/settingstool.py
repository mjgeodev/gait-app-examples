# -*- coding: utf-8 -*-

import json
import math
import os

import arcpy


class SettingsTool:
    def __init__(
        self,
    ):
        self.label = "06 - Create Settings File"
        self.description = "Create Settings File"

    def getParameterInfo(
        self,
    ):
        gait_home = arcpy.Parameter(
            name="gait_home",
            displayName="GAIT Home",
            direction="Input",
            datatype="GPString",
            parameterType="Required",
        )
        curr_proj = arcpy.mp.ArcGISProject("CURRENT")
        gait_home.value = os.getenv("GAIT_HOME", curr_proj.homeFolder)

        num_fel0 = arcpy.Parameter(
            name="num_fel0",
            displayName="Number of FEL0",
            direction="Input",
            datatype="GPLong",
            parameterType="Required",
        )
        num_fel0.value = 5

        num_fel1 = arcpy.Parameter(
            name="num_fel1",
            displayName="Number of FEL1",
            direction="Input",
            datatype="GPLong",
            parameterType="Required",
        )
        num_fel1.value = 5

        num_fel2 = arcpy.Parameter(
            name="num_fel2",
            displayName="Number of FEL2",
            direction="Input",
            datatype="GPLong",
            parameterType="Required",
        )
        num_fel2.value = 5

        spatial_ref = arcpy.Parameter(
            name="spatial_ref",
            displayName="Export Spatial Reference",
            direction="Input",
            datatype="GPSpatialReference",
            parameterType="Required",
        )
        spatial_ref.value = arcpy.SpatialReference(4326)

        disable_auth = arcpy.Parameter(
            name="disable_auth",
            displayName="Disable Authentication",
            direction="Input",
            datatype="GPBoolean",
            parameterType="Required",
        )
        disable_auth.value = True

        auth_portal_url = arcpy.Parameter(
            name="auth_portal_url",
            displayName="Auth Portal URL",
            direction="Input",
            datatype="GPString",
            parameterType="Optional",
        )
        auth_portal_url.value = "https://replace-my-domain.com/portal"

        auth_group_id = arcpy.Parameter(
            name="auth_group_id",
            displayName="Auth Group ID",
            direction="Input",
            datatype="GPString",
            parameterType="Optional",
        )
        auth_group_id.value = "replace-my-auth-group-id"

        return [
            gait_home,
            num_fel0,
            num_fel1,
            num_fel2,
            spatial_ref,
            disable_auth,
            auth_portal_url,
            auth_group_id,
        ]

    def isLicensed(
        self,
    ):
        return True

    def updateParameters(
        self,
        parameters,
    ):
        disable_auth = parameters[5].value
        parameters[6].enabled = not disable_auth
        parameters[7].enabled = not disable_auth

    def updateMessages(
        self,
        parameters,
    ):
        if not parameters[5].value:
            if not parameters[6].valueAsText or not parameters[6].valueAsText.strip():
                parameters[6].setErrorMessage("Auth Portal URL is required when authentication is enabled.")
            if not parameters[7].valueAsText or not parameters[7].valueAsText.strip():
                parameters[7].setErrorMessage("Auth Group ID is required when authentication is enabled.")

    def execute(
        self,
        parameters,
        _,
    ):
        config_home = parameters[0].valueAsText
        num_fel0 = parameters[1].value
        num_fel1 = parameters[2].value
        num_fel2 = parameters[3].value
        spatial_ref = parameters[4].value
        disable_auth = parameters[5].value
        auth_portal_url = parameters[6].valueAsText or ""
        auth_group_id = parameters[7].valueAsText or ""

        curr_proj = arcpy.mp.ArcGISProject("CURRENT")
        proj_name = os.path.split(curr_proj.homeFolder)[-1]
        active_view = curr_proj.activeView
        if not hasattr(active_view, 'camera'):
            arcpy.AddError(
                "Please make sure the map view is active by, for example, closing the open attribute table."
            )
            return

        extent = active_view.camera.getExtent()
        center_x = (extent.XMin + extent.XMax) / 2
        center_y = (extent.YMin + extent.YMax) / 2
        center_point = arcpy.Point(center_x, center_y)
        center_geometry = arcpy.PointGeometry(center_point, extent.spatialReference)
        wgs84_sr = arcpy.SpatialReference(4326)
        center_wgs84 = center_geometry.projectAs(wgs84_sr)
        lon = center_wgs84.firstPoint.X
        lat = center_wgs84.firstPoint.Y

        base, _ = os.path.splitext(curr_proj.filePath)
        crs_inp = f"EPSG:{spatial_ref.factoryCode}"
        utm_zone = math.floor((lon + 180) / 6) + 1
        if lat >= 0:
            crs_out = f"EPSG:326{utm_zone:02d}"
        else:
            crs_out = f"EPSG:327{utm_zone:02d}"
        doc = {
            "title": f"{proj_name} GeoAgent",
            "version": "0.1",
            "llm_model_name": os.getenv("LLM_MODEL_NAME", "azure/gpt-4.1"),
            "emb_model_name": os.getenv("EMB_MODEL_NAME", "multi-qa-mpnet-base-cos-v1"),
            "crs_inp": crs_inp,
            "crs_out": crs_out,
            "geometry": "geometry",
            "objectid": "OBJECTID",
            "num_fel0": num_fel0,
            "num_fel1": num_fel1,
            "num_fel2": num_fel2,
            "disable_auth": disable_auth,
            "auth_portal_url": auth_portal_url,
            "auth_group_id": auth_group_id,
        }
        fastapi = os.path.join(config_home, "fastapi")
        if not os.path.exists(fastapi):
            fastapi = config_home

        settings_json = os.path.join(fastapi, "settings.json")
        arcpy.AddMessage(f"Writing {settings_json}")
        with open(settings_json, mode="w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2, ensure_ascii=False)
