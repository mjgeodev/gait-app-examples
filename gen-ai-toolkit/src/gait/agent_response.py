from __future__ import annotations

from dataclasses import dataclass


class AgentBase:
    """Marker base class for all agent types (Agent, UAgent)."""
    pass


@dataclass
class AgentResponse:
    """Agent response.

    :param finish_reason: The reason why the agent finishes the conversation. Like stop, tool_call, etc...
    :param content: The content of the agent response.
    :param agent: Optional agent to transfer the conversation to.
    """
    finish_reason: str | None = None
    content: str | None = None
    agent: AgentBase | None = None
