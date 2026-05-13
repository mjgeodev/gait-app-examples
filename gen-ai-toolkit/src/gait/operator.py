import json
import logging
from abc import ABC, abstractmethod
from typing import List, Optional

from .agent import Agent
from .dialog import Dialog
from .utils import s_message, t_message
from .params_factory import ParamsFactory


class Supervisor(ABC):
    """Abstract class to implement a Supervisor.

    The Supervisor routes messages to agents.
    """

    @abstractmethod
    def __call__(
            self,
            dialog: Dialog,
    ) -> Optional[Agent]:
        """Route a message to an agent.

        :param dialog: The message log.
        :return: A reference to an agent.
        """

    @abstractmethod
    def close(
            self,
    ) -> None:
        """Close the supervisor.

        Close open resources.
        """


_SUPERVISOR_SYSTEM_PROMPT = """
# Role

You are a Supervisor that routes each user message to the best-fit agent by calling `transfer_to_agent`.

# Agents

{{AGENTS}}

# Instructions

- If the user's message is a follow-up (e.g., "yes", "tell me more", a clarification, or a related question), keep the **same agent** that last responded.
- Otherwise, match the user's intent to the agent whose description is most relevant.
- If no agent fits, use agent_name="unknown".
"""


class SupervisorLLM(Supervisor):
    def __init__(
            self,
            model: str,
            agents: Optional[List[Agent]] = None,
            system_prompt: Optional[str] = None,
            temperature: float = 0.0,
            **kwargs,
    ) -> None:
        """Initialize the Supervisor based on LiteLLM.

        :param model: The model to use.
        :param agents: The list of agents.
        :param system_prompt: Optional system prompt. Defaults to _SUPERVISOR_SYSTEM_PROMPT.
        :param temperature: Optional temperature to use. Defaults to 0.0.
        :param kwargs: Additional optional parameters to pass to the model.
        """
        if not model:
            raise ValueError("Model is required.")
        self.model = model
        self.agent_dict = {_agent.name: _agent for _agent in agents or []}
        self.system_prompt = system_prompt or _SUPERVISOR_SYSTEM_PROMPT
        self.temperature = temperature
        self.params = kwargs or {}
        self.params_factory = ParamsFactory()
        self.logger = logging.getLogger(self.__class__.__name__)
        self._last_agent_name = None

    def _get_agents(
            self,
    ) -> str:
        return "\n".join([f"<agent_name>{_.name}</agent_name><agent_description>{_.description}</agent_description>"
                          for _ in
                          self.agent_dict.values()])

    def __call__(
            self,
            dialog: Dialog,
    ) -> Optional[Agent]:
        from litellm import completion

        agents = self._get_agents()
        system_prompt = self.system_prompt.replace("{{AGENTS}}", agents)
        messages = [s_message(system_prompt)]
        messages.extend(dialog)
        tools = [{
            "type": "function",
            "function": {
                "name": "transfer_to_agent",
                "description": "Transfer the conversation to a specialized agent. Call this function with the agent_name that best matches the user's request based on agent capabilities.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "agent_name": {
                            "type": "string",
                            "description": "The exact name of the agent to transfer to. Must match one of the available agent names.",
                        },
                    },
                    "required": ["agent_name"],
                    "additionalProperties": False,
                },
                "strict": True,
            },
        }]
        params = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "tool_choice": {"type": "function", "function": {"name": "transfer_to_agent"}},
            "temperature": self.temperature,
            **self.params,
        }
        params = self.params_factory(params)
        try:
            response = completion(**params)
            agent = None
            agent_name = None

            for choice in response.choices:
                message = choice.message
                dialog += message

                if message.content:
                    self.logger.info(message.content)

                if not message.tool_calls:
                    self.logger.warning("No tool calls in response. Model may not be following instructions.")
                    continue

                for tool_call in message.tool_calls:
                    function = tool_call.function
                    self.logger.info(f"Calling function `{function.name}`")
                    if function.name == "transfer_to_agent":
                        try:
                            args = json.loads(function.arguments)
                            agent_name = args.get("agent_name")

                            if not agent_name:
                                self.logger.error("Empty agent_name in tool call arguments")
                                continue

                            agent = self.agent_dict.get(agent_name)

                            if agent:
                                content = f"Transferring to agent: {agent_name}"
                                self.logger.info(content)
                                self._last_agent_name = agent_name
                                dialog += t_message(
                                    content,
                                    tool_call.function.name,
                                    tool_call.id)
                            else:
                                self.logger.warning(
                                    f"Agent '{agent_name}' not found in agent_dict. Available agents: {list(self.agent_dict.keys())}")
                            break
                        except json.JSONDecodeError as e:
                            self.logger.error(f"Failed to parse tool arguments: {e}")
                            continue
                break  # Process the first choice only.

            if not agent and agent_name != "unknown":
                self.logger.error(
                    f"Failed to route to any agent. Attempted: {agent_name}, Last successful: {self._last_agent_name}")

            return agent

        except Exception as e:
            self.logger.error(f"Exception during agent routing: {e}", exc_info=True)
            return None

    def close(
            self,
    ) -> None:
        """Close the supervisor.

        Close open resources.
        """
        return


# Backward-compatible aliases.
Operator = Supervisor
OperatorLLM = SupervisorLLM
