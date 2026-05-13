# -*- coding: utf-8 -*-

import os
import sys
from typing import Tuple

import arcpy
from gait import (
    FEL1,
    FEL2,
    FELFlow,
    KBManager,
    Layers,
    ObserverBase,
    get_search_distance,
)


class AddMessageObserver(ObserverBase):
    """Observer for FEL operations that outputs to ArcGIS toolbox messages."""

    def _emit(
        self,
        message: str,
        is_exception: bool = False,
        **kwargs,
    ) -> None:
        """Emit the message to ArcGIS toolbox.

        Args:
            message: The message with category prefix already formatted
            is_exception: Whether this is an exception message
            **kwargs: Additional context data
        """
        if is_exception:
            arcpy.AddError(message)
        else:
            arcpy.AddMessage(message)


class FELSelect:
    def __init__(
        self,
    ):
        self.label = "04 - Select Existing Locations"
        self.description = "Select Existing Locations"
        sys.path.insert(
            0,
            os.path.join(
                os.environ["APPDATA"],
                "python",
                f"python{sys.version_info[0]}{sys.version_info[1]}",
                "site-packages",
            ),
        )
        self._kb_manager = KBManager.load()

    def getParameterInfo(
        self,
    ):
        prompt = arcpy.Parameter(
            name="prompt",
            displayName="Prompt",
            direction="Input",
            datatype="String",
            parameterType="Required",
        )
        prompt.value = "Show all "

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

        llm_model = arcpy.Parameter(
            name="llm_model",
            displayName="LLM Model",
            direction="Input",
            datatype="String",
            parameterType="Required",
            category="Advanced",
        )
        llm_model.value = os.getenv(
            "LLM_MODEL_NAME", "azure/" + os.getenv("AZURE_API_DEPLOYMENT", "gpt-4.1")
        )

        use_uri = arcpy.Parameter(
            name="use_uri",
            displayName="Use URI Rather Than Name",
            direction="Input",
            datatype="GPBoolean",
            parameterType="Optional",
            category="Advanced",
        )

        exec_query = arcpy.Parameter(
            name="exec_query",
            displayName="Execute FEL Query",
            direction="Input",
            datatype="GPBoolean",
            parameterType="Optional",
            category="Advanced",
        )
        exec_query.value = True

        return [
            prompt,
            kb_name,
            llm_model,
            use_uri,
            exec_query,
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

    def _get_overlap_type(
        self,
        relation: str,
    ) -> Tuple[str, str]:
        match relation:
            case "notIntersects":
                return "INVERT", "INTERSECT"
            case "withinDistance":
                return "NOT_INVERT", "WITHIN_A_DISTANCE_GEODESIC"
            case "notWithinDistance":
                return "INVERT", "WITHIN_A_DISTANCE_GEODESIC"
            case "contains":
                return "NOT_INVERT", "CONTAINS"
            case "notContains":
                return "INVERT", "CONTAINS"
            case "within":
                return "NOT_INVERT", "WITHIN"
            case "notWithin":
                return "INVERT", "WITHIN"
            case "near":
                return "NOT_INVERT", "WITHIN_A_DISTANCE_GEODESIC"
            case _:
                return "NOT_INVERT", "INTERSECT"

    def execute(
        self,
        parameters,
        _,
    ):
        prompt = parameters[0].valueAsText
        kb_name = parameters[1].valueAsText
        llm_model = parameters[2].valueAsText
        use_uri = parameters[3].value
        exec_query = parameters[4].value
        kb_path = self._kb_manager.get_entry(kb_name).kb_path

        try:
            project = arcpy.mp.ArcGISProject("CURRENT")
            active_view = project.activeView
            layers = Layers.load_cache(kb_path)
            fel_flow = FELFlow(
                kb_path=kb_path,
                model=llm_model,
            )
            fel = fel_flow(prompt, observer=AddMessageObserver())
            arcpy.AddMessage(str(fel))
            if exec_query:
                if isinstance(fel, FEL1):
                    if use_uri:
                        layer = (
                            layers.find_layer_opt(fel.layer)
                            .map(lambda _: _.uri)
                            .get_or_else(fel.layer)
                        )
                    else:
                        layer = fel.layer
                    arcpy.AddMessage(f"SelectLayerByAttribute::{layer}")
                    arcpy.management.SelectLayerByAttribute(
                        layer, "NEW_SELECTION", fel.where
                    )
                    if hasattr(active_view, "zoomToAllLayers"):
                        active_view.zoomToAllLayers(selection_only=True)
                elif isinstance(fel, FEL2):
                    if use_uri:
                        layer1 = (
                            layers.find_layer_opt(fel.layer1)
                            .map(lambda _: _.uri)
                            .get_or_else(fel.layer1)
                        )
                        layer2 = (
                            layers.find_layer_opt(fel.layer2)
                            .map(lambda _: _.uri)
                            .get_or_else(fel.layer2)
                        )
                    else:
                        layer1 = fel.layer1
                        layer2 = fel.layer2

                    arcpy.management.SelectLayerByAttribute(
                        layer1, "NEW_SELECTION", fel.where1 or "1=1"
                    )
                    arcpy.management.SelectLayerByAttribute(
                        layer2, "NEW_SELECTION", fel.where2 or "1=1"
                    )

                    if fel.relation:
                        invert, overlap_type = self._get_overlap_type(fel.relation)
                        search_distance = get_search_distance(fel.distance, fel.unit)
                        arcpy.AddMessage(
                            f"SelectLayerByLocation({layer1}, {overlap_type}, {layer2}, {search_distance}, {invert})"
                        )
                        arcpy.management.SelectLayerByLocation(
                            layer1,
                            overlap_type,
                            layer2,
                            search_distance,
                            "SUBSET_SELECTION",
                            invert,
                        )
                        if fel.where2:
                            arcpy.management.SelectLayerByAttribute(
                                layer2, selection_type="CLEAR_SELECTION"
                            )
                        if hasattr(active_view, "zoomToAllLayers"):
                            active_view.zoomToAllLayers(selection_only=True)
                else:
                    arcpy.AddError(
                        f"Not matching FEL1 or FEL2. Try again by refining your prompt."
                    )
        except Exception as e:
            arcpy.AddError(f"Error: {e}")

    def postExecute(
        self,
        parameters,
    ):
        return
