from __future__ import annotations

import json
from collections import ChainMap
from dataclasses import dataclass, field

from .summ_stat import SummaryStatisticModel, SummaryStatisticTextMeta
from ..agent import Agent
from ..observer import Observer
from ..dialog import Dialog
from ..fel import Layers
from ..flow import Node
from ..scratchpad import Scratchpad
from ..skill import Skill
from ..skills import Skills


@dataclass
class SummaryStatisticText:
    """Agent that converts summary statistics JSON into English text.

    Uses a lazy-loaded Agent initialized with the SummaryStatistics skill.

    :attr skill_path: Path to the skill directory.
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
            summary_statistic: SummaryStatisticModel,
            dialog: Dialog | None = None,
            scratchpad: Scratchpad | None = None,
            observer: Observer | None = None,
            **kwargs,
    ) -> SummaryStatisticTextMeta | None:
        layer = self.layers.find_layer(summary_statistic.layer)
        _dialog = dialog or Dialog.instance()
        _dialog += self.skill.render(layer)
        _dialog += summary_statistic.model_dump_json()
        resp = self.agent(_dialog, scratchpad=scratchpad, observer=observer)
        return SummaryStatisticTextMeta(
            text=resp.content,
            meta=summary_statistic,
        )


class SummaryStatisticJSON(Node):
    """Node that extracts summary statistics parameters from user queries using an LLM.

    SummaryStatisticJSON processes a user query and uses an LLM to extract summary statistics
    parameters such as the target layer, field statistics, WHERE clause, and case
    fields. It renders layer context into the skill instructions and returns a
    SummaryStatisticModel object that can be executed by downstream nodes.

    :attr agent: Agent configured with SummaryStatisticModel response format for parameter extraction.
    """

    def __init__(
            self,
            layers: Layers,
            skills: Skills,
            **kwargs,
    ) -> None:
        """Initialize SummaryStatisticJSON with skill and layer context.

        :param layers: Layers collection for rendering skill instructions.
        :param skills: Skills collection to load the SummaryStatisticJSON skill from.
        :param kwargs: Additional arguments passed to the Agent.
        """
        super().__init__()
        skill = skills[self.__class__.__name__]
        json_schema = json.dumps(
            SummaryStatisticModel.model_json_schema(), indent=2, ensure_ascii=False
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
            response_format=SummaryStatisticModel,
            temperature=0.0,
            **params,
        )

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Extract summary statistics parameters from the user query.

        Processes the dialog history and user prompt to generate summary statistics
        parameters, validates the response as a SummaryStatisticModel object, and stores
        it in the scratchpad for execution by downstream nodes.

        :param scratchpad: Session state containing dialog history and user prompt.
        :param observer: Callback handler for message events.
        :param dialog: An optional Dialog instance.
        :return: Default node action to continue flow execution.
        """
        if not dialog:
            dialog = Dialog.instance()
        dialog += scratchpad.prompt
        resp = self.agent(dialog, scratchpad=scratchpad, observer=observer)
        from ..chat import ChatDataSummStat, ChatResponse
        summ_stat = SummaryStatisticModel.model_validate_json(resp.content)
        scratchpad.chat_response = ChatResponse(
            message=scratchpad.get("message", ""),
            call="summ_stat",
            data=ChatDataSummStat(
                layer=summ_stat.layer,
                where=summ_stat.where,
                field_statistics=summ_stat.field_statistics,
                case_field=summ_stat.case_field,
            )
        )
        return Node.DEFAULT
