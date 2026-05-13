from __future__ import annotations

import json
from collections import ChainMap
from dataclasses import dataclass, field

from .summ_within import SummarizeWithinModel, SummarizeWithinTextMeta
from ..agent import Agent
from ..observer import Observer
from ..dialog import Dialog
from ..fel import Layers
from ..flow import Node
from ..scratchpad import Scratchpad
from ..skill import Skill
from ..skills import Skills


@dataclass
class SummarizeWithinText:
    """Agent that converts Summarize Within JSON into English text.

    Uses a lazy-loaded Agent initialized with the SummarizeWithin skill.

    :attr agent_kwargs: Additional keyword arguments passed to Agent initialization.
    """

    layers: Layers | None = None
    agent_kwargs: dict = field(default_factory=dict)
    _skill: Skill | None = field(default=None, init=False, repr=False)
    _agent: Agent | None = field(default=None, init=False, repr=False)

    def __post_init__(
            self,
    ):
        """Validate that layers are provided."""
        if self.layers is None:
            raise ValueError("layers cannot be None")

    @property
    def skill(
            self,
    ) -> Skill:
        if self._skill is None:
            self._skill = Skill.load_by_name(self.__class__.__name__)
        return self._skill

    @property
    def agent(
            self,
    ) -> Agent:
        if self._agent is None:
            params = self.skill.frontmatter | self.agent_kwargs
            self._agent = Agent(**params)
        return self._agent

    def __call__(
            self,
            summarize_within: SummarizeWithinModel,
            dialog: Dialog | None = None,
            scratchpad: Scratchpad | None = None,
            observer: Observer | None = None,
            **kwargs,
    ) -> SummarizeWithinTextMeta | None:
        layer1 = self.layers.find_layer(summarize_within.layer1)
        layer2 = self.layers.find_layer(summarize_within.layer2)
        _dialog = dialog or Dialog.instance()
        _dialog += self.skill.render(dict(layer1=layer1, layer2=layer2))
        _dialog += summarize_within.model_dump_json()
        resp = self.agent(_dialog, scratchpad=scratchpad, observer=observer)
        return SummarizeWithinTextMeta(
            text=resp.content,
            meta=summarize_within,
        )


class SummarizeWithinJSON(Node):
    """Node that extracts Summarize Within parameters from user queries using an LLM.

    SummarizeWithinJSON processes a user query and uses an LLM to extract Summarize Within
    parameters such as the target layers, aggregation fields, and WHERE clause.
    It renders layer context into the skill instructions and returns a
    SummarizeWithinModel object that can be executed by downstream nodes.

    :attr agent: Agent configured with SummarizeWithinModel response format for parameter extraction.
    :attr layers: The layers collection for validation and schema generation.
    """

    def __init__(
            self,
            layers: Layers,
            skills: Skills,
            **kwargs,
    ) -> None:
        """Initialize SummarizeWithinJSON with skill and layer context.

        :param layers: Layers collection for rendering skill instructions.
        :param skills: Skills collection to load the SummarizeWithinJSON skill from.
        :param kwargs: Additional arguments passed to the Agent.
        """
        super().__init__()
        skill = skills[self.__class__.__name__]
        json_schema = json.dumps(
            SummarizeWithinModel.model_json_schema(), indent=2, ensure_ascii=False
        )
        instructions = skill.render2(
            json_schema=json_schema,
            layers=layers
        )
        params = ChainMap(
            skill.frontmatter,
            kwargs,
        )
        self.agent = Agent(
            instructions=instructions,
            response_format=SummarizeWithinModel,
            temperature=0.0,
            **params,
        )

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Extract Summarize Within parameters from the user query.

        Processes the dialog history and user prompt to generate Summarize Within
        parameters, validates the response as a SummarizeWithinModel object, and stores
        it in the scratchpad for execution by downstream nodes.

        :param scratchpad: Session state containing dialog history and user prompt.
        :param observer: Callback handler for message events.
        :param dialog: An optional Dialog instance.
        :return: Default node action to continue flow execution.
        """
        if dialog is None:
            dialog = Dialog.instance()
        dialog += scratchpad.prompt
        resp = self.agent(dialog, scratchpad=scratchpad, observer=observer)
        from ..chat import ChatDataSummWithin, ChatResponse
        summ_within = SummarizeWithinModel.model_validate_json(resp.content)
        scratchpad.chat_response = ChatResponse(
            message=scratchpad.get("message", ""),
            call="summ_within",
            data=ChatDataSummWithin(
                layer1=summ_within.layer1,
                layer2=summ_within.layer2,
                where1=summ_within.where1,
                where2=summ_within.where2,
                field_statistics=summ_within.field_statistics,
            )
        )
        return Node.DEFAULT
