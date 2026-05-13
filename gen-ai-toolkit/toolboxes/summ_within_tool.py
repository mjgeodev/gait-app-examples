# -*- coding: utf-8 -*-

import os

import arcpy

from gait import (
    SummarizeWithinCollection,
    SummarizeWithinGenerator,
    SummarizeWithinText,
)
from summtool import SummTool


class SummWithinTool(SummTool):
    """Tool for creating and managing summarize within configurations."""

    def __init__(
        self,
    ):
        """Define the Summarize Within tool."""
        super().__init__()
        self.label = "KB - Create Summarize Within"
        self.description = "Create Summarize Within"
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

            agent = SummarizeWithinText(layers, agent_kwargs=agent_kwargs)
            summ_within_gen = SummarizeWithinGenerator(layers)
            summ_within_col = SummarizeWithinCollection()
            arcpy.SetProgressor(
                "step", "Creating Summarize Within...", 0, num_examples, 1
            )
            try:
                for _ in range(num_examples):
                    summ_within = summ_within_gen()
                    text_meta = agent(summ_within)
                    summ_within_col += text_meta
                    arcpy.SetProgressorPosition()
            finally:
                arcpy.ResetProgressor()

            summ_within_json = os.path.join(kb_path, "SummarizeWithin.json")
            summ_within_col.dump(summ_within_json)
            messages.addMessage(f"Successfully created {summ_within_json}")

        except Exception as e:
            messages.addError(f"Error creating summarize within: {str(e)}")
