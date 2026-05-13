from __future__ import annotations

from collections import ChainMap

from .chat_response import ChatResponse
from ..agent import Agent
from ..dialog import Dialog
from ..flow import Node
from ..observer import Observer
from ..scratchpad import Scratchpad
from ..skills import Skills


class ChatAgent(Node):
    """Terminal agent that generates conversational responses to user queries.

    This node uses an LLM to process user messages and generate natural language
    responses based on the conversation history. It's typically used as the final
    output node in the chat flow to provide user-facing responses.

    :attr skill: Skill instance for rendering instructions at exec time.
    :attr params: Merged parameters from skill frontmatter and constructor kwargs.
    """

    def __init__(
            self,
            skills: Skills,
            **kwargs,
    ) -> None:
        """Initialize the ChatAgent with settings and load instructions.

        :param skills: Skills collection to load the ChatAgent skill from.
        :param kwargs: Additional arguments passed to the Agent.
        """
        super().__init__()
        self.skill = skills[self.__class__.__name__]
        self.params = ChainMap(
            self.skill.frontmatter,
            kwargs,
        )

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Execute the agent to generate a conversational response.

        Processes the dialog history and user prompt to generate a response,
        stores it in the scratchpad, and notifies listeners via on_message callback.

        :param scratchpad: Session state containing dialog history and user prompt.
        :param observer: Callback handler for message events.
        :param dialog: An optional Dialog instance.
        :return: Default node action to continue flow execution.
        """
        if not dialog:
            dialog = Dialog.instance()
        instructions = self.skill.render2()
        agent = Agent(
            instructions=instructions,
            **self.params
        )
        dialog += scratchpad.prompt
        resp = agent(
            dialog_or_prompt=dialog,
            scratchpad=scratchpad,
            observer=observer
        )
        scratchpad.chat_response = ChatResponse(message=resp.content)
        return Node.DEFAULT
