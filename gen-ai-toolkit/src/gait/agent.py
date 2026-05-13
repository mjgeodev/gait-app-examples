from __future__ import annotations

import inspect
import json
import os
from typing import Callable

from pydantic import BaseModel

from .agent_response import AgentBase, AgentResponse
from .dialog import Dialog
from .license import requires_license
from .observer import Observer
from .params_factory import ParamsCallable, ParamsFactory
from .scratchpad import Scratchpad, __SCRATCHPAD__
from .types import InstructionType
from .utils import function_to_tool, generate_small_uuid, pydantic_to_tool, s_message, t_message


class Agent(AgentBase):
    """An agent that can perform functions.
    """

    def __init__(
            self,
            model: str | None = None,
            name: str | None = None,
            description: str | None = None,
            instructions: InstructionType | None = None,
            functions: list[Callable] | None = None,
            functions_strict: bool = True,
            parameters_required: bool = True,
            parameters_callable: ParamsCallable | None = None,
            **kwargs,
    ) -> None:
        """Initialize the agent with kwargs.

        :param model: The model to use for the agent. Default is 'ollama_chat/llama3.2:latest'.
        :param name: The name of the agent.
        :param description: The description of the agent. This is the system prompt when the agent is started.
        :param instructions: The instructions to show when the agent is started. This can be a string or a callable.
        :param functions: The functions that the agent can use.
        :param functions_strict: Whether to require all functions to be OpenAI strict. Default is True.
        :param parameters_required: Whether to require all functions to have required parameters. Default is True.
        :param parameters_callable: A callable that returns a dictionary of parameters to pass to the model.
        :param kwargs: Optional extra LLMLite parameters to pass to the model.
        """
        if model is None:
            model = os.getenv("LLM_MODEL_NAME", None)
        if model is None or model.strip() == "":
            raise ValueError("Parameter model is required.")
        if description is None or description.strip() == "":
            description = "You are a helpful AI agent."
        self.messages = []
        """The messages that the agent has processed.
        This is used to keep track of the conversation history.
        And will be fully populated after the first call to the agent.
        """
        self.model = model
        self.name = name or f"Agent-{self.model}-{generate_small_uuid()}"
        self.description = description
        self.instructions = instructions or description
        self.functions = functions or []
        self.functions_strict = functions_strict
        self.parameters_required = parameters_required
        self.parameters_callable = parameters_callable or ParamsFactory()
        self.params = kwargs

    def __eq__(
            self,
            other: object,
    ) -> bool:
        """Override the equal operator to compare agents by name only."""
        return self.name == other.name if isinstance(other, Agent) else False

    def __ne__(
            self,
            other: object,
    ) -> bool:
        """Override the not equal operator to compare agents by name only."""
        return not self.__eq__(other)

    def __str__(
            self,
    ) -> str:
        """Return string representation using the agent name."""
        return self.name

    def _func_dict(
            self,
    ) -> dict[str, Callable]:
        """Convert the functions to a dictionary with function names as keys."""
        result = {}
        for func in self.functions:
            if hasattr(func, "__name__"):
                # Regular functions and classes (including BaseModel subclasses).
                result[func.__name__] = func
            else:
                # Callable instances without __name__ — use class name.
                result[func.__class__.__name__] = func
        return result

    def _needs_scratchpad(
            self,
    ) -> set[str]:
        """Return the set of function names that accept a __SCRATCHPAD__ parameter."""
        result = set()
        for func in self.functions:
            if callable(func) and not (isinstance(func, type) and issubclass(func, BaseModel)):
                sig = inspect.signature(func)
                if __SCRATCHPAD__ in sig.parameters:
                    name = func.__name__ if hasattr(func, "__name__") else func.__class__.__name__
                    result.add(name)
        return result

    @requires_license("agent")
    def __call__(
            self,
            dialog_or_prompt: Dialog | str,
            scratchpad: Scratchpad | None = None,
            observer: Observer | None = None,
    ) -> AgentResponse:
        """Process the dialog and return an agent response.

        :param dialog_or_prompt: An instance of Dialog or a string.
        :param scratchpad: The scratchpad to use for the agent. Default is an in-memory scratchpad.
        :param observer: The observer to use for the agent. Default is a no-op observer.
        :return: The agent response.
        """
        import litellm
        from litellm import completion

        if scratchpad is None:
            scratchpad = Scratchpad.instance()

        if observer is None:
            observer = Observer.instance()

        agent_response = AgentResponse(agent=self)
        # Create an instance of Dialog if dialog is a string.
        _dialog = dialog_or_prompt if isinstance(dialog_or_prompt,
            Dialog) else Dialog.instance() + str(dialog_or_prompt)
        observer(self.name, category="start", agent=self, dialog=_dialog)
        try:
            # Execute the instructions with the scratchpad if callable.
            content = self.instructions(scratchpad) if callable(self.instructions) else self.instructions
            # Create the messages
            messages = [s_message(content)] if content else []
            messages.extend(_dialog)
            # Convert the functions to tools.
            tools = []
            for func in self.functions:
                if inspect.isclass(func) and issubclass(func, BaseModel):
                    tools.append(pydantic_to_tool(func))
                elif callable(func):
                    tools.append(function_to_tool(
                        func,
                        self.functions_strict,
                        self.parameters_required))
            # Drop any parameters that are not supported by the model.
            supported_params = litellm.get_supported_openai_params(self.model) or []
            supported_params = supported_params + ["api_base", "api_key", "api_version"]
            params = {k: v for k, v in self.params.items() if k in supported_params}
            params = {
                "model": self.model,
                "messages": messages,
                "tools": tools or None,
                "drop_params": True,
                "n": 1,
                **params,
            }
            params = self.parameters_callable(params)
            # Invoke the model.
            comp_resp = completion(**params)
            func_dict = self._func_dict()
            needs_scratchpad = self._needs_scratchpad()
            for choice in comp_resp.choices:
                agent_response.finish_reason = choice.finish_reason
                choice_message = choice.message
                # Append the choice message to the dialog.
                _dialog += choice_message
                observer(choice_message.content or "", category="content")
                agent_response.content = choice_message.content
                # Invoke the functions if any.
                for tool_call in choice_message.tool_calls or []:
                    observer(f"{tool_call.function.name}({tool_call.function.arguments})", category="function", func_name=tool_call.function.name)
                    func_name = tool_call.function.name
                    if func_name in func_dict:
                        func = func_dict[func_name]
                        args = json.loads(tool_call.function.arguments)
                        # Invoke the function and get the content.
                        match func:
                            case _ if isinstance(func, type) and issubclass(func, BaseModel):
                                # Here we assume the function is a pydantic model and has a __call__ method.
                                try:
                                    content = func(**args)(__SCRATCHPAD__=scratchpad)
                                except Exception as e:
                                    observer(str(e), category="exception")
                                    content = "\n".join([
                                        f"Error in calling the tool '{func_name}' with {tool_call.function.arguments}.",
                                        str(e),
                                    ])
                            case _ if callable(func):
                                if func_name in needs_scratchpad:
                                    args[__SCRATCHPAD__] = scratchpad
                                try:
                                    content = func(**args)
                                except Exception as e:
                                    observer(str(e), category="exception")
                                    content = "\n".join([
                                        f"Error in calling the tool '{func_name}' with {tool_call.function.arguments}.",
                                        str(e),
                                    ])
                            case _:
                                raise ValueError(f"Unsupported function type: {type(func)}")
                        # Update the content based on the type.
                        match content:
                            case bool() | int() | float() | str():
                                content = str(content)
                            case dict() | list():
                                content = json.dumps(content, ensure_ascii=False)
                            case Agent() as agent:
                                agent_response.agent = agent
                                content = f"Transfer to agent '{agent.name}'."
                            # Handle the case when the function returns a pydantic model.
                            case BaseModel() as model:
                                content = json.dumps(model.model_dump(mode="python"), ensure_ascii=False)
                            case _:
                                raise ValueError(f"Unsupported response type: {type(content)}")
                        observer(content, category="return")
                        # Append the content to the dialog.
                        _dialog += t_message(
                            content,
                            func_name,
                            tool_call.id)
                    else:
                        raise ValueError(f"Error: Function '{func_name}' is not found.")
                break  # Process the first choice only.

            # Update the messages in the agent response.
            self.messages = list(_dialog)
        finally:
            observer(self.name, category="end", agent=self)
        return agent_response


def main() -> None:
    import typer
    app = typer.Typer()

    @app.command()
    def _command(
            model: str = typer.Option(
                os.environ.get("LLM_MODEL_NAME", "azure/gpt-4.1"),
                "--model",
                "-m",
                help="LLM model name."
            ),
            prompt: str = typer.Option(
                "What is the meaning of the number 42 in SciFi?",
                "--prompt",
                "-p",
                help="Prompt to use."
            ),
    ) -> None:
        agent = Agent(model=model)
        print(agent(prompt).content)

    app()


if __name__ == "__main__":
    main()
