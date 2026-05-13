# -*- coding: utf-8 -*-

import colorsys
import json
import math
import os

import arcpy
from arcpy.cim.CIMSymbolizers import CIMSimpleRenderer, CIMClassBreaksRenderer, CIMUniqueValueRenderer
from arcpy.cim.CIMSymbols import CIMPointSymbol, CIMLineSymbol, CIMPolygonSymbol
from arcpy.cim.CIMColor import CIMRGBColor, CIMHSVColor
from arcpy.cim.CIMSymbols import CIMSolidStroke, CIMSolidFill, CIMVectorMarker
from arcpy.cim.CIMSymbolizers import CIMUniqueValueClass


def _cim_color(
        color,
):
    match color:
        case CIMHSVColor():
            h = color.values[0] / 100.0
            s = color.values[1] / 100.0
            v = color.values[2] / 100.0
            a = color.values[3] / 100.0
            r_norm, g_norm, b_norm = colorsys.hsv_to_rgb(h, s, v)

            # Convert normalized RGB values to 0-255 range for typical display
            r = int(r_norm * 255)
            g = int(g_norm * 255)
            b = int(b_norm * 255)
            return [r, g, b, a]
        case CIMRGBColor():
            if len(color.values) == 4:
                color.values[0] = int(color.values[0])
                color.values[1] = int(color.values[1])
                color.values[2] = int(color.values[2])
                if color.values[3] > 1.0:
                    color.values[3] /= 100.0
            return color.values
        case _:
            return [255, 255, 255, 1.0]


def _cim_symbol(
        symbol,
        doc,
):
    for s in symbol.symbolLayers:
        match s:
            case CIMSolidStroke():
                doc["outline"] = {"width": s.width, "color": _cim_color(s.color)}
            case CIMSolidFill():
                doc["color"] = _cim_color(s.color)
            case CIMVectorMarker():
                doc["size"] = s.size
                for m in s.markerGraphics:
                    _cim_symbol(m.symbol, doc)
            case _:
                pass


def _cim_line(
        symbol,
        doc,
):
    for s in symbol.symbolLayers:
        match s:
            case CIMSolidStroke():
                doc["width"] = s.width
                doc["color"] = _cim_color(s.color)
            case _:
                pass


def _cim_simple(
        symbol,
):
    doc = {}
    match symbol:
        case CIMPointSymbol():
            doc["type"] = "simple-marker"
            _cim_symbol(symbol, doc)
        case CIMLineSymbol():
            doc["type"] = "simple-line"
            _cim_line(symbol, doc)
        case CIMPolygonSymbol():
            doc["type"] = "simple-fill"
            _cim_symbol(symbol, doc)

    return doc


def _cim_unique_value_class(
        clazz: CIMUniqueValueClass,
):
    return {
        "value": clazz.label,
        "symbol": _cim_simple(clazz.symbol.symbol)
    }


def _cim_unique_value_infos(
        groups,
):
    for group in groups:
        return [_cim_unique_value_class(_) for _ in group.classes]
    return []


def _cim_class_break(
        b,
):
    return {"label": b.label, "maxValue": b.upperBound, "symbol": _cim_simple(b.symbol.symbol)}


def _cim_renderer(
        cim,
):
    doc = {}
    match cim:
        case CIMSimpleRenderer():
            doc["type"] = "simple"
            doc["symbol"] = _cim_simple(cim.symbol.symbol)
        case CIMUniqueValueRenderer():
            doc["type"] = "unique-value"
            doc["field"] = cim.fields[0]
            if len(cim.fields) > 1:
                doc["field1"] = cim.fields[1]
            if len(cim.fields) > 2:
                doc["field2"] = cim.fields[2]
            if cim.defaultSymbol:
                doc["defaultSymbol"] = _cim_simple(cim.defaultSymbol.symbol)
            doc["uniqueValueInfos"] = _cim_unique_value_infos(cim.groups)
        case CIMClassBreaksRenderer():
            doc["type"] = "class-breaks"
            doc["field"] = cim.field
            cbi = [_cim_class_break(b) for b in cim.breaks]
            doc["classBreakInfos"] = cbi
        case _:
            pass
    return doc


class ConfigTool:
    def __init__(
            self,
    ):
        self.label = "05 - Create Config Files"
        self.description = "Create Config Files"
        self.exclude_names = (
            "shape",
            "objectid",
            "globalid",
            "shape_length",
            "shape_area",
            "shape__length",
            "shape__area",
            "st_area(shape)",
            "st_perimeter(shape)",
        )

    def getParameterInfo(
            self,
    ):
        include_layer = arcpy.Parameter(
            displayName="Include Layer(s)",
            name="include_layer",
            datatype="GPFeatureLayer",
            parameterType="Optional",
            direction="Input",
            multiValue=True,
        )

        exclude_layer = arcpy.Parameter(
            displayName="Exclude Layer(s)",
            name="exclude_layer",
            datatype="GPFeatureLayer",
            parameterType="Optional",
            direction="Input",
            multiValue=True,
        )

        gait_home = arcpy.Parameter(
            name="gait_home",
            displayName="GAIT Home",
            direction="Input",
            datatype="GPString",
            parameterType="Required",
        )
        curr_proj = arcpy.mp.ArcGISProject("CURRENT")
        gait_home.value = os.getenv("GAIT_HOME", curr_proj.homeFolder)

        return [
            gait_home,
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
            _,
    ):
        config_home = parameters[0].valueAsText
        include_text = parameters[1].valueAsText
        exclude_text = parameters[2].valueAsText

        include_layers = include_text.split(";") if include_text else []
        exclude_layers = exclude_text.split(";") if exclude_text else []
        include_layers = [_.replace("'", "") for _ in include_layers]
        exclude_layers = [_.replace("'", "") for _ in exclude_layers]

        if "GAIT_HOME" not in os.environ:
            arcpy.AddWarning("Env variable GAIT_HOME is not set. Using the project home folder.")

        curr_proj = arcpy.mp.ArcGISProject("CURRENT")
        proj_name = os.path.split(curr_proj.homeFolder)[-1]
        active_view = curr_proj.activeView
        if not hasattr(active_view, 'camera'):
            arcpy.AddError(
                "Please make sure the map view is active by, for example, closing the open attribute table."
            )
            return
        # Get the current extent from the map view
        extent = active_view.camera.getExtent()

        # Calculate center coordinates
        center_x = (extent.XMin + extent.XMax) / 2
        center_y = (extent.YMin + extent.YMax) / 2

        # Create point geometry for center
        center_point = arcpy.Point(center_x, center_y)
        center_geometry = arcpy.PointGeometry(center_point, extent.spatialReference)

        # Project to WGS84
        wgs84_sr = arcpy.SpatialReference(4326)
        center_wgs84 = center_geometry.projectAs(wgs84_sr)

        # Extract lat/lon
        lon = center_wgs84.firstPoint.X
        lat = center_wgs84.firstPoint.Y

        # Convert scale to Web Mercator zoom level
        current_scale = active_view.camera.scale
        zoom_level = math.log2(591657527.591555 / current_scale)
        zoom_level = max(1, min(14, math.floor(zoom_level)))

        layers_doc = {}
        config_doc = {
            "debug": True,
            "speechRecognition": {
                "autoSend": True,
                "gracePeriodMs": 1500,
                "language": "en-US"
            },
            "portal": {
                "portalUrl": "https://www.arcgis.com",
                "clientId": ""
            },
            "api": {
                "baseUrl": "http://localhost:8000"
            },
            "header": {
                "title": f"{proj_name} GeoAgent",
                "placeholder": "What do you want to see?"
            },
            "map": {
                "defaults": {
                    "center": [lon, lat],
                    "zoom": zoom_level
                }
            },
            "layers": layers_doc
        }
        layer_list = curr_proj.activeMap.listLayers()
        for layer in layer_list:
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
            layer_name = layer.longName
            arcpy.AddMessage(f"Processing {layer_name}...")
            cim = layer.getDefinition("V3")
            title = cim.name.replace("_", " ").title()
            renderer = _cim_renderer(cim.renderer)
            aliases = {}
            fields_infos = []
            layer_doc = {
                "displayField": cim.featureTable.displayField,
                "aliases": aliases,
                "popupTemplate": {
                    "title": f"{title} Information",
                    "content": [{
                        "type": "fields",
                        "fieldInfos": fields_infos,
                    }]
                },
                "renderer": renderer,
            }
            layers_doc[cim.name] = layer_doc
            for f in cim.featureTable.fieldDescriptions:
                if f.visible and f.fieldName.lower() not in self.exclude_names:
                    alias = f.alias.replace("_", " ").title()
                    aliases[f.fieldName] = alias
                    fields_infos.append({
                        "fieldName": f.fieldName,
                        "label": alias,
                    })

            if len(fields_infos) == 0:
                desc = arcpy.Describe(layer)
                for f in desc.fields:
                    if f.type != "Geometry" and f.name.lower() not in self.exclude_names:
                        alias = f.aliasName.replace("_", " ").title()
                        aliases[f.name] = alias
                        fields_infos.append({
                            "fieldName": f.name,
                            "label": alias,
                        })

        suffix = ""
        dist_path = os.path.join(config_home, "fastapi", "webapp-react", "dist")
        if not os.path.exists(dist_path):
            dist_path = config_home
            suffix = "-webapp-react"

        config_json = os.path.join(dist_path, f"config{suffix}.json")
        arcpy.AddMessage(f"Writing {config_json}")
        with open(config_json, mode="w", encoding="utf-8") as f:
            json.dump(config_doc, f, indent=2, ensure_ascii=False)

        admin_doc = {
            "arcgis": {
                "disableAuth": True,
                "appId": "YOUR_ARCGIS_APP_ID",
                "portalUrl": "https://your-organization.maps.arcgis.com",
                "requiredGroupId": "YOUR_GROUP_ID_HERE"
            },
            "api": {
                "baseUrl": "http://localhost:8000"
            },
            "header": {
                "title": "Gen AI Toolkit Admin Panel",
                "logo": {
                    "src": "/admin/genaitoolkitlogo.svg",
                    "alt": "Gen AI Toolkit Logo",
                    "width": 32,
                    "height": 30
                }
            }
        }

        suffix = ""
        dist_path = os.path.join(config_home, "fastapi", "admin", "dist")
        if not os.path.exists(dist_path):
            dist_path = config_home
            suffix = "-admin"

        config_json = os.path.join(dist_path, f"config{suffix}.json")
        arcpy.AddMessage(f"Writing {config_json}")
        with open(config_json, mode="w", encoding="utf-8") as f:
            json.dump(admin_doc, f, indent=2, ensure_ascii=False)
