from __future__ import annotations

from dataclasses import dataclass, field

from ..agent import Agent
from ..agent import Observer
from ..dialog import Dialog
from ..scratchpad import Scratchpad
from ..skill import Skill


@dataclass
class Humanize:
    """Agent that creates a humanized version of a given text.

    Uses a lazy-loaded Agent initialized with the Humanize skill.

    :attr agent_kwargs: Additional keyword arguments passed to Agent initialization.
    """

    agent_kwargs: dict = field(default_factory=dict)
    _skill: Skill | None = field(default=None, init=False, repr=False)
    _agent: Agent | None = field(default=None, init=False, repr=False)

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
            text: str,
            dialog: Dialog | None = None,
            scratchpad: Scratchpad | None = None,
            observer: Observer | None = None,
            **kwargs,
    ) -> str:
        _dialog = dialog or Dialog.instance()
        _dialog += self.skill.render(scratchpad)
        _dialog += text
        resp = self.agent(_dialog, scratchpad=scratchpad, observer=observer)
        return resp.content
