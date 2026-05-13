# -*- coding: utf-8 -*-

import os
import random

import arcpy
from gait import (
    FELTextMeta,
    KBManager,
    Route,
    Routes,
    SummaryStatisticCollection,
    SummarizeWithinCollection,
    get_filesystem,
)


class RoutesTool:
    """Tool for creating route configurations."""

    def __init__(
            self,
    ) -> None:
        """Define the Routes tool."""
        self.label = "KB - Create Routes"
        self.description = "Create Routes"
        self.canRunInBackground = True
        self._kb_manager = KBManager.load()

    def getParameterInfo(
            self,
    ):
        """Define the tool parameters."""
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

        num_fel = arcpy.Parameter(
            displayName="Number of FEL",
            name="num_fel",
            datatype="GPLong",
            parameterType="Required",
            direction="Input"
        )
        num_fel.value = 10

        num_summ_stat = arcpy.Parameter(
            displayName="Number of Summary Statistic",
            name="num_summ_stat",
            datatype="GPLong",
            parameterType="Required",
            direction="Input"
        )
        num_summ_stat.value = 10

        num_summ_within = arcpy.Parameter(
            displayName="Number of Summarize Within",
            name="num_summ_within",
            datatype="GPLong",
            parameterType="Required",
            direction="Input"
        )
        num_summ_within.value = 10

        name_fel = arcpy.Parameter(
            displayName="FEL Route Name",
            name="name_fel",
            datatype="GPString",
            parameterType="Required",
            direction="Input"
        )
        name_fel.value = "fel"

        name_summ_stat = arcpy.Parameter(
            displayName="Summary Statistic Route Name",
            name="name_summ_stat",
            datatype="GPString",
            parameterType="Required",
            direction="Input"
        )
        name_summ_stat.value = "summary"

        name_summ_within = arcpy.Parameter(
            displayName="Summarize Within Route Name",
            name="name_summ_within",
            datatype="GPString",
            parameterType="Required",
            direction="Input"
        )
        name_summ_within.value = "within"

        return [
            kb_name,
            num_fel,
            num_summ_stat,
            num_summ_within,
            name_fel,
            name_summ_stat,
            name_summ_within,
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

    def execute(
            self,
            parameters,
            messages,
    ):
        try:
            kb_name = parameters[0].valueAsText
            kb_path = self._kb_manager.get_entry(kb_name).kb_path
            num_fel = parameters[1].value
            num_summ_stat = parameters[2].value
            num_summ_within = parameters[3].value
            name_fel = parameters[4].valueAsText
            name_summ_stat = parameters[5].valueAsText
            name_summ_within = parameters[6].valueAsText

            fs = get_filesystem(kb_path)

            routes_json = os.path.join(kb_path, "Routes.json")
            if fs.exists(routes_json):
                routes_bak = os.path.join(kb_path, "Routes_bak.json")
                fs.copy(routes_json, routes_bak)

            routes = Routes()

            # FEL0
            fel0_dir = os.path.join(kb_path, "FEL0", "data.json")
            if fs.exists(fel0_dir):
                fel0_tm = FELTextMeta.load(kb_path, "FEL0")
                items = fel0_tm.examples
                picked = random.sample(items, min(num_fel, len(items)))
                utterances = [item.text for item in picked]
                routes += Route(
                    name=name_fel,
                    utterances=utterances,
                    description="Find Existing Locations",
                    score_threshold=0.5,
                )

            # Summary Statistic
            summ_stat_json = os.path.join(kb_path, "SummaryStatistic.json")
            if fs.exists(summ_stat_json):
                summ_stat_col = SummaryStatisticCollection.load(summ_stat_json)
                items = list(summ_stat_col)
                picked = random.sample(items, min(num_summ_stat, len(items)))
                utterances = [item.text for item in picked]
                routes += Route(
                    name=name_summ_stat,
                    utterances=utterances,
                    description="Summary Statistics",
                    score_threshold=0.5,
                )

            # Summarize Within
            summ_within_json = os.path.join(kb_path, "SummarizeWithin.json")
            if fs.exists(summ_within_json):
                summ_within_col = SummarizeWithinCollection.load(summ_within_json)
                items = list(summ_within_col)
                picked = random.sample(items, min(num_summ_within, len(items)))
                utterances = [item.text for item in picked]
                routes += Route(
                    name=name_summ_within,
                    utterances=utterances,
                    description="Summarize Within",
                    score_threshold=0.5,
                )

            routes.dump(routes_json)
            messages.addMessage(f"Successfully created {routes_json}")

        except Exception as e:
            messages.addError(f"Error creating routes: {str(e)}")

    def postExecute(
            self,
            parameters,
    ):
        """This method takes place after outputs are processed and added to the display."""
        return
