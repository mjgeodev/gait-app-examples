# -*- coding: utf-8 -*-

import os

import arcpy

from gait import (
    SummaryStatisticCollection,
    SummaryStatisticGenerator,
    SummaryStatisticText,
)
from summtool import SummTool


class SummStatTool(SummTool):
    """Tool for creating and managing summary statistic configurations."""

    def __init__(
        self,
    ):
        """Define the Summary Statistics tool."""
        super().__init__()
        self.label = "KB - Create Summary Statistics"
        self.description = "Create Summary Statistics"
        self.canRunInBackground = True

    def execute(
        self,
        parameters,
        messages,
    ):
        try:
            # Get parameter values
            kb_name = parameters[0].valueAsText
            kb_path = self._kb_manager.get_entry(kb_name).kb_path
            num_examples = parameters[1].value
            model_name = parameters[2].valueAsText
            model_params = parameters[3].value

            # kbase = KBase.load(kb_path, kb_name)
            # layers = kbase.layers
            from gait import Layers
            layers = Layers.load(kb_path)

            # Convert model_params from GPValueTable to dict
            agent_kwargs = (
                {row[0]: row[1] for row in model_params} if model_params else {}
            )
            agent_kwargs["model"] = model_name

            agent = SummaryStatisticText(layers, agent_kwargs=agent_kwargs)
            summ_stat_gen = SummaryStatisticGenerator(layers)
            summ_stat_col = SummaryStatisticCollection()
            arcpy.SetProgressor(
                "step", "Creating Summary Statistics...", 0, num_examples, 1
            )
            try:
                for _ in range(num_examples):
                    summ_stat = summ_stat_gen()
                    text_meta = agent(summ_stat)
                    summ_stat_col += text_meta
                    arcpy.SetProgressorPosition()
            finally:
                arcpy.ResetProgressor()

            summ_stat_json = os.path.join(kb_path, "SummaryStatistic.json")
            summ_stat_col.dump(summ_stat_json)
            messages.addMessage(f"Successfully created {summ_stat_json}")

        except Exception as e:
            messages.addError(f"Error creating summary statistics: {str(e)}")
