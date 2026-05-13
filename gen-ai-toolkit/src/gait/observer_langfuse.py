from __future__ import annotations

import os
from typing import Optional, Self

from .observer import Observer
from .utils import generate_small_uuid


class ObserverLangfuse(Observer):
    """Langfuse GAIT observer."""

    def __init__(
            self,
            public_key: Optional[str] = None,
            auth_check: bool = True,
    ):
        self._langfuse = None
        public_key = os.getenv("LANGFUSE_PUBLIC_KEY", public_key)
        if public_key is None:
            raise EnvironmentError("Env var LANGFUSE_PUBLIC_KEY is not set.")
        self._client = self.langfuse.Langfuse()
        if auth_check:
            self._client.auth_check()
        self._start_span = None
        self._agent_span = None
        self._func_span = None

    def __enter__(
            self,
    ) -> Self:
        return self

    def __exit__(
            self,
            _exc_type,
            _exc_val,
            _exc_tb,
    ) -> bool:
        self.shutdown()
        return False

    async def __aenter__(
            self,
    ) -> Self:
        """Enter an async context manager.

        :return: Self.
        """
        return self

    async def __aexit__(
            self,
            _exc_type,
            _exc_val,
            _exc_tb,
    ) -> bool:
        """Exit an async context manager.

        Close open resources.
        """
        self.shutdown()
        return False

    def shutdown(
            self,
    ) -> None:
        if self._func_span:
            self._func_span.end()
            self._func_span = None
        if self._agent_span:
            self._agent_span.end()
            self._agent_span = None
        if self._start_span:
            self._start_span.end()
            self._start_span = None
        if self._client:
            self._client.shutdown()
            self._client = None

    @property
    def langfuse(
            self,
    ):
        """Lazy-loaded langfuse module."""
        if self._langfuse is None:
            try:
                import langfuse
                self._langfuse = langfuse
            except ImportError:
                raise ImportError(
                    "langfuse is required. Install with: "
                    "pip install langfuse"
                )
        return self._langfuse

    def __call__(
            self,
            message: str,
            category: str | None = None,
            **kwargs,
    ) -> None:
        """Handle observer events."""
        if category == "handoff":
            from_agent = kwargs.get("from_agent")
            to_agent = kwargs.get("to_agent")
            if self._start_span and from_agent and to_agent:
                span = self._start_span.start_span(name="handoff", input=from_agent.name, output=to_agent.name)
                span.end()
        elif category == "start":
            self._start_span = self._client.start_span(
                name=f"gait-{generate_small_uuid()}",
                input=message,
            )
        elif category == "end":
            pass
        elif category == "iteration":
            pass
        elif category == "content":
            if message:
                if self._agent_span:
                    self._agent_span.update(output=message)
                if self._start_span:
                    self._start_span.update(output=message)
        elif category == "function":
            func_name = kwargs.get("func_name")
            if func_name and self._agent_span:
                if self._func_span:
                    self._func_span.end()
                self._func_span = self._agent_span.start_span(name=func_name)
                self._func_span.update(input=message)
        elif category == "observation":
            if self._func_span:
                self._func_span.update(output=message or "No Observation")
                self._func_span.end()
                self._func_span = None
        elif category == "exception":
            if self._func_span:
                self._func_span.update(output=message)
                self._func_span.end()
                self._func_span = None
        elif category == "agent_start":
            agent = kwargs.get("agent")
            dialog = kwargs.get("dialog")
            if agent and self._agent_span is None:
                if self._start_span:
                    self._agent_span = self._start_span.start_span(name=agent.name)
                else:
                    self._agent_span = self._client.start_span(name=agent.name)
            if dialog and self._agent_span:
                last_msg = None
                for msg in dialog:
                    last_msg = msg
                if last_msg:
                    self._agent_span.update(input=last_msg["content"])
        elif category == "agent_end":
            agent = kwargs.get("agent")
            if agent and self._agent_span is not None:
                self._agent_span.end()
                self._agent_span = None

    async def acall(
            self,
            message: str,
            category: str | None = None,
            **kwargs,
    ) -> None:
        """Handle async observer events."""
        self.__call__(message, category=category, **kwargs)
