# -*- coding: utf-8 -*-

import os
import sys
import tempfile
import webbrowser

import arcpy
import mistune
from cachetools.func import lru_cache
from textwrap import dedent
from gait import Agent, KBManager


class FELPrompt:
    def __init__(
            self,
    ):
        self.label = "Prompt Locations Metadata"
        self.description = "Prompt Locations Metadata"
        self._kb_manager = KBManager.load()
        self.system_template = dedent("""
        You are an expert GIS analyst. You will be provided with a user prompt and a description of GIS layers.
        The following are the GIS layers with their shape types and field information:
        {layers}

        Instructions:
        - Understand the user's prompt and identify relevant GIS layers and fields.
        - Make sure that sample questions to not contain aggregate functions like summation, average, min, max, count, etc.
        - Make sure to NOT add any markdown, HTML, or code blocks in your response.

        Now, answer the user prompt based on the above GIS layers.
        """).strip()
        sys.path.insert(
            0,
            os.path.join(
                os.environ["APPDATA"],
                "python",
                f"python{sys.version_info[0]}{sys.version_info[1]}",
                "site-packages"))

    def getParameterInfo(
            self,
    ):
        prompt = arcpy.Parameter(
            name="prompt",
            displayName="Prompt",
            direction="Input",
            datatype="String",
            parameterType="Required"
        )

        kb_name = arcpy.Parameter(
            name="kb_name",
            displayName="KB Name",
            direction="Input",
            datatype="GPString",
            parameterType="Required",
            category="Advanced",
        )
        kb_names = self._kb_manager.names
        kb_name.filter.type = "ValueList"
        kb_name.filter.list = kb_names
        if kb_names:
            kb_name.value = kb_names[0]

        model = arcpy.Parameter(
            name="model",
            displayName="Model",
            direction="Input",
            datatype="String",
            parameterType="Required",
            category="Advanced",
        )
        model.value = os.getenv(
            "LLM_MODEL_NAME",
            "azure/" + os.getenv("AZURE_API_DEPLOYMENT", "gpt-4.1")
        )

        return [
            prompt,
            kb_name,
            model,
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

    @lru_cache
    def read_layers_json(
            self,
            kb_path: str,
    ) -> str:
        layers_json = os.path.join(kb_path, "Layers.json")
        if not os.path.exists(layers_json):
            arcpy.AddError(f"{layers_json} does not exist.")
            return ""
        with open(layers_json, mode="r", encoding="utf-8") as f:
            return f.read()

    def execute(
            self,
            parameters,
            _,
    ):
        prompt = parameters[0].valueAsText
        kb_name = parameters[1].valueAsText
        kb_path = self._kb_manager.get_entry(kb_name).kb_path
        model = parameters[2].valueAsText
        try:
            arcpy.AddMessage(model)
            arcpy.AddMessage(prompt)
            layers = self.read_layers_json(kb_path)
            agent = Agent(
                model=model,
                instructions=self.system_template.format(layers=layers),
                temperature=0.1,
            )
            response = agent(prompt)
            body = mistune.html(response.content)
            html = dedent(f"""
            <!DOCTYPE html>
            <html>
            <head><title>FEL Prompt</title></head>
            <body>{body}</body>
            </html>
            """).strip()
            with tempfile.NamedTemporaryFile(mode="w", suffix='.html', delete=False) as f:
                f.write(html)
                webbrowser.open(f'file://{f.name}')
        except Exception as e:
            arcpy.AddError(f"Error: {e}")

    def postExecute(
            self,
            parameters,
    ):
        return
