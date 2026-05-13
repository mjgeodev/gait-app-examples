from __future__ import annotations

import logging
from typing import Generator

from .dialog import Dialog
from .observer import Observer
from .operator import Supervisor
from .scratchpad import Scratchpad


class Agency:
    def __init__(
            self,
            supervisor: Supervisor,
            dialog: Dialog | None = None,
            scratchpad: Scratchpad | None = None,
            observer: Observer | None = None,
    ) -> None:
        """Initialize the Agency.

        :param supervisor: The supervisor to use for routing messages to agents.
        :param dialog: Optional Dialog instance. If not provided, an in-memory dialog is used.
        :param scratchpad: Optional Scratchpad instance. If not provided, an in-memory scratchpad is used.
        :param observer: Optional Observer instance. If not provided, a no-op observer is used.
        """
        if supervisor is None:
            raise ValueError("Parameter supervisor is required.")
        self.supervisor = supervisor
        self.dialog = dialog or Dialog.instance()
        self.scratchpad = scratchpad or Scratchpad.instance()
        self.observer = observer or Observer.instance()
        self.logger = logging.getLogger(self.__class__.__name__)
        self._terminate = False

    def terminate(
            self,
    ) -> None:
        """Terminate the agency iteration.
        """
        self._terminate = True

    def __call__(
            self,
            prompt: str,
            iterations: int = 10,
    ) -> Generator:
        """Start the agency iterations.

        :param prompt: The initial prompt.
        :param iterations: The maximum number of iterations. Defaults to 10.
        """
        self.dialog += prompt
        self._terminate = False
        iteration = 0
        last_agent = None
        self.observer(prompt, category="start")
        while not self._terminate and iteration < iterations:
            iteration += 1
            agent = self.supervisor(self.dialog)
            if agent is not None:
                self.observer(f"{iteration} Started.", category="iteration")
                if last_agent is not None and last_agent != agent:
                    self.observer(f"{last_agent.name} -> {agent.name}", category="handoff")
                last_agent = agent
                yield agent(self.dialog, self.scratchpad, self.observer)
            else:
                self.logger.error("Did not receive an agent from the supervisor, terminating the agency.")
                self._terminate = True

        self.observer(f"Agency finished after {iteration} iteration(s).", category="end")
