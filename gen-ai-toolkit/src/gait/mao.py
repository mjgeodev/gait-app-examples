from __future__ import annotations

from typing import AsyncGenerator, Generator

from .agent import Agent
from .dialog import Dialog
from .observer import Observer
from .scratchpad import Scratchpad
from .u_agent import UAgent
from .utils import u_message


class MAO:
    """Multi Agent Orchestrator.
    """

    def __init__(
            self,
            agent: Agent | UAgent,
            dialog: Dialog | None = None,
            scratchpad: Scratchpad | None = None,
            observer: Observer | None = None,
    ) -> None:
        """Initialize the Multi Agent Orchestrator.

        :param agent: The initial agent.
        :param scratchpad: Optional Scratchpad instance. If not provided, an in-memory scratchpad is used.
        :param observer: Optional Observer instance. If not provided, a no-op observer is used.
        """
        if agent is None:
            raise ValueError("Agent is required.")
        self.agent = agent
        self.dialog = dialog or Dialog.instance()
        self.scratchpad = scratchpad or Scratchpad.instance()
        self.observer = observer or Observer.instance()
        self._terminate = False

    def terminate(
            self,
    ):
        """Terminate the MAO iteration.
        """
        self._terminate = True

    def __call__(
            self,
            prompt: str,
            iterations: int = 10,
    ) -> Generator:
        """Start the orchestration with a prompt.

        :param prompt: The user prompt to process.
        :type prompt: str
        :param iterations: The maximum number of iterations to run. Default is 10.
        :type iterations: int
        :return: A generator that yields the agent responses.
        """
        self.dialog += u_message(prompt)
        self._terminate = False
        iteration = 0
        self.observer(prompt, category="mao start")
        try:
            while not self._terminate and iteration < iterations:
                iteration += 1
                self.observer(f"{iteration} started.", category="iteration")
                agent_response = self.agent(self.dialog, self.scratchpad, self.observer)
                if self.agent != agent_response.agent:
                    self.observer(f"Handoff from {self.agent.name} to {agent_response.agent.name}.", category="handoff", from_agent=self.agent, to_agent=agent_response.agent)
                    self.agent = agent_response.agent
                yield agent_response
        finally:
            self.observer(f"MAO ended after {iteration} iterations.", category="mao end")

    async def acall(
            self,
            prompt: str,
            iterations: int = 10,
    ) -> AsyncGenerator:
        """Start the async orchestration with a prompt.

        :param prompt: The user prompt to process.
        :param iterations: The maximum number of iterations to run. Default is 10.
        """
        self.dialog += u_message(prompt)
        self._terminate = False
        iteration = 0
        await self.observer.acall(prompt, category="start")
        try:
            while not self._terminate and iteration < iterations:
                iteration += 1
                await self.observer.acall(f"{iteration} started.", category="iteration")
                agent_response = await self.agent(self.dialog, self.scratchpad, self.observer)
                if self.agent != agent_response.agent:
                    await self.observer.acall(f"Handoff from {self.agent.name} to {agent_response.agent.name}.", category="handoff", from_agent=self.agent, to_agent=agent_response.agent)
                    self.agent = agent_response.agent
                yield agent_response
        finally:
            await self.observer.acall(f"MAO ended after {iteration} iterations.", category="end")


class _MAO2Result:
    """Internal helper class that supports both sync and async iteration."""

    def __init__(
            self,
            mao2: "MAO2",
            prompt: str,
            iterations: int,
    ) -> None:
        self.mao2 = mao2
        self.prompt = prompt
        self.iterations = iterations

    def __iter__(
            self,
    ) -> Generator:
        """Support synchronous iteration."""
        yield from self.mao2._sync_call(self.prompt, self.iterations)

    def __aiter__(
            self,
    ) -> AsyncGenerator:
        """Support asynchronous iteration."""
        return self.mao2._async_call(self.prompt, self.iterations)


class MAO2(MAO):
    """Multi Agent Orchestrator with a unified sync / async interface.

    This class extends MAO and provides a __call__ method that returns
    a result object supporting both synchronous and asynchronous iteration.
    """

    def __call__(
            self,
            prompt: str,
            iterations: int = 10,
    ) -> _MAO2Result:
        """Start the orchestration with a prompt.

        Returns a result object that supports both sync and async iteration.

        Usage:
            # Synchronous iteration
            for response in mao2(prompt):
                process(response)

            # Asynchronous iteration
            async for response in mao2(prompt):
                await process(response)

        :param prompt: The user prompt to process.
        :type prompt: str
        :param iterations: The maximum number of iterations to run. Default is 10.
        :type iterations: int
        :return: A result object supporting both sync and async iteration.
        """
        return _MAO2Result(self, prompt, iterations)

    def _sync_call(
            self,
            prompt: str,
            iterations: int = 10,
    ) -> Generator:
        """Internal synchronous call implementation."""
        self.dialog += u_message(prompt)
        self._terminate = False
        iteration = 0
        self.observer(prompt, category="start")
        try:
            while not self._terminate and iteration < iterations:
                iteration += 1
                self.observer(f"Iteration {iteration} started.", category="iteration")
                agent_response = self.agent(self.dialog, self.scratchpad, self.observer)
                if self.agent != agent_response.agent:
                    self.observer(
                        f"Handoff from {self.agent.name} to {agent_response.agent.name}.",
                        category="handoff",
                        from_agent=self.agent,
                        to_agent=agent_response.agent)
                    self.agent = agent_response.agent
                yield agent_response
        finally:
            self.observer(f"MAO2 ended after {iteration} iterations.", category="end")

    async def _async_call(
            self,
            prompt: str,
            iterations: int = 10,
    ) -> AsyncGenerator:
        """Internal asynchronous call implementation."""
        self.dialog += u_message(prompt)
        self._terminate = False
        iteration = 0
        await self.observer.acall(prompt, category="start")
        try:
            while not self._terminate and iteration < iterations:
                iteration += 1
                await self.observer.acall(f"{iteration} started.", category="iteration")
                agent_response = await self.agent(self.dialog, self.scratchpad, self.observer)
                if self.agent != agent_response.agent:
                    await self.observer.acall(
                        f"Handoff from {self.agent.name} to {agent_response.agent.name}.",
                        category="handoff",
                        from_agent=self.agent,
                        to_agent=agent_response.agent)
                    self.agent = agent_response.agent
                yield agent_response
        finally:
            await self.observer.acall(f"MAO2 ended after {iteration} iterations.", category="end")
