from __future__ import annotations

import asyncio
import inspect
import json
import logging
import os
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, Callable, Self

if TYPE_CHECKING:
    from mcp import ClientSession

from pydantic import BaseModel

from .agent_response import AgentBase, AgentResponse
from .dialog import Dialog
from .license import requires_license
from .mcp_server import MCPServer
from .observer import Observer
from .params_factory import ParamsCallable, ParamsFactory
from .scratchpad import Scratchpad, __SCRATCHPAD__
from .types import InstructionType
from .utils import (
    function_to_tool,
    generate_small_uuid,
    pydantic_to_tool,
    s_message,
    t_message,
)

logger = logging.getLogger(__name__)


class UAgent(AgentBase):
    """Unified Agent that combines local functions and MCP server tools.

    Supports both local Python callables/Pydantic models and remote MCP (Model Context Protocol)
    server tools. Provides a unified async interface for executing agent-based workflows.

    💡 Usage Example:

    from gait import UAgent
    from mcp import ClientSession

    # Define local function
    def calculate(x: float, y: float) -> float:
      '''Calculate sum of two numbers.'''
      return x + y

    # Initialize agent with both local and MCP tools
    agent = UAgent(
      model="azure/gpt-4.1",
      functions=[calculate],
      mcp_servers=[mcp_server],  # Your MCP server
      instructions="You are a helpful assistant with access to local and remote tools."
    )

    # Use with async context manager
    async with agent:
      response = await agent("What is 5 plus 3?")
      print(response.content)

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
            mcp_servers: list[MCPServer | ClientSession] | None = None,
            **kwargs,
    ) -> None:
        """Initialize the unified agent.

        :param model: The model to use. Required. Defaults to LLM_MODEL_NAME env var.
        :param name: The name of the agent. Auto-generated if not provided.
        :param description: The description of the agent.
        :param instructions: The system instructions/prompt. Can be a string or callable.
        :param functions: List of local callable functions or Pydantic model classes.
        :param functions_strict: Whether to require all functions to be OpenAI strict. Default is True.
        :param parameters_required: Whether to require all functions to have required parameters. Default is True.
        :param parameters_callable: A callable that returns a dictionary of parameters to pass to the model.
        :param mcp_servers: List of MCPServer or ClientSession instances for remote tools.
        :param kwargs: Additional parameters to pass to the LLM.
        """
        if model is None:
            model = os.getenv("LLM_MODEL_NAME", None)
        if model is None or model.strip() == "":
            raise ValueError("Parameter model is required.")

        self.model = model
        self.name = name or f"UAgent-{self.model}-{generate_small_uuid()}"
        self.description = description or "You are a helpful AI assistant with access to local and remote tools."
        self.instructions = instructions or self.description
        self.functions = functions or []
        self.functions_strict = functions_strict
        self.parameters_required = parameters_required
        self.parameters_callable = parameters_callable or ParamsFactory()
        self.mcp_servers = mcp_servers or []
        self.params = kwargs

        self.messages: list[dict[str, Any]] = []
        """The messages that the agent has processed."""

        # Local function tools
        self._functions_dict: dict[str, Callable] = {}
        self._needs_scratchpad: set[str] = set()

        # MCP server tools
        self._tools_list: list[dict] = []
        self._tools_dict: dict[str, MCPServer | ClientSession] = {}

    def __eq__(
            self,
            other: object,
    ) -> bool:
        """Check equality based on the agent name."""
        return self.name == other.name if isinstance(other, UAgent) else False

    def __ne__(
            self,
            other: object,
    ) -> bool:
        """Check inequality based on agent name."""
        return not self.__eq__(other)

    def __str__(
            self,
    ) -> str:
        """Return string representation."""
        return self.name

    async def init_tools(
            self,
    ) -> None:
        """Initialize and fetch tools from MCP servers.

        Must be called before using the agent with MCP servers.
        This is typically done via async context manager (__aenter__).
        """
        from mcp import ClientSession
        from litellm.experimental_mcp_client.tools import transform_mcp_tool_to_openai_tool

        self._tools_list = []
        self._tools_dict = {}

        async def _fetch_tools(server):
            if not isinstance(server, (MCPServer, ClientSession)):
                raise TypeError(f"Expected MCPServer or ClientSession, got {type(server)}")
            mcp_tools = await server.list_tools()
            if isinstance(server, ClientSession):
                mcp_tools = mcp_tools.tools
            return server, mcp_tools

        results = await asyncio.gather(*(_fetch_tools(s) for s in self.mcp_servers))
        tools_by_name: dict[str, dict] = {}
        for server, mcp_tools in results:
            for tool in mcp_tools:
                if tool.name in self._tools_dict:
                    logger.warning(f"MCP tool '{tool.name}' already registered; overwriting.")
                self._tools_dict[tool.name] = server
                tools_by_name[tool.name] = transform_mcp_tool_to_openai_tool(tool)
        self._tools_list = list(tools_by_name.values())

    async def __aenter__(
            self,
    ) -> Self:
        """Async context manager entry. Initializes MCP tools."""
        await self.init_tools()
        return self

    async def __aexit__(
            self,
            exc_type,
            exc_val,
            exc_tb,
    ):
        """Async context manager exit."""
        return False

    def _build_local_tools(
            self,
    ) -> list[dict]:
        """Build OpenAI tool definitions from local functions.

        :return: List of OpenAI tool definitions.
        """
        tools = []
        self._functions_dict = {}
        self._needs_scratchpad = set()

        for func in self.functions:
            if inspect.isclass(func) and issubclass(func, BaseModel):
                tools.append(pydantic_to_tool(func))
                self._functions_dict[func.__name__] = func
            elif callable(func):
                tools.append(function_to_tool(func, self.functions_strict, self.parameters_required))
                name = func.__name__ if hasattr(func, "__name__") else func.__class__.__name__
                self._functions_dict[name] = func
                # Pre-compute scratchpad needs to avoid inspect.signature() per tool call.
                sig = inspect.signature(func)
                if __SCRATCHPAD__ in sig.parameters:
                    self._needs_scratchpad.add(name)

        return tools

    async def _call_local_function(
            self,
            func_name: str,
            args: dict,
            scratchpad: Scratchpad,
            agent_response: AgentResponse | None = None,
    ) -> str:
        """Execute a local function and return its result as a string.

        :param func_name: Name of the function to call.
        :param args: Arguments for the function.
        :param scratchpad: Scratchpad for sharing state between function calls.
        :param agent_response: AgentResponse to update on agent handoff.
        :return: String representation of the function result.
        """
        func = self._functions_dict.get(func_name)
        if not func:
            return f"Error: Function '{func_name}' not found."

        try:
            if isinstance(func, type) and issubclass(func, BaseModel):
                # Pydantic model - instantiate and call
                content = func(**args)(__SCRATCHPAD__=scratchpad)
            elif callable(func):
                if func_name in self._needs_scratchpad:
                    args[__SCRATCHPAD__] = scratchpad
                content = func(**args)
                # Await coroutines from async functions.
                if inspect.isawaitable(content):
                    content = await content
            else:
                return f"Error: Unsupported function type for '{func_name}'."

            # Convert result to string
            match content:
                case bool() | int() | float() | str():
                    return str(content)
                case dict() | list():
                    return json.dumps(content, ensure_ascii=False)
                case AgentBase() as agent:
                    if agent_response is not None:
                        agent_response.agent = agent
                    return f"Transfer to agent '{agent.name}'."
                case BaseModel() as model:
                    return json.dumps(model.model_dump(mode="python"), ensure_ascii=False)
                case _:
                    return json.dumps({"result": str(content)}, ensure_ascii=False)

        except Exception as e:
            return f"Error calling function '{func_name}': {str(e)}"

    async def _call_mcp_tool(
            self,
            tool_name: str,
            args: dict,
    ) -> str:
        """Execute an MCP tool and return its result as a string.

        :param tool_name: Name of the MCP tool to call.
        :param args: Arguments for the tool.
        :return: String representation of the tool result.
        """
        from mcp import ClientSession
        from litellm import experimental_mcp_client as mcp_client

        mcp_server = self._tools_dict.get(tool_name)
        if not mcp_server:
            return f"Error: MCP tool '{tool_name}' not found in any server."

        try:
            if isinstance(mcp_server, ClientSession):
                # Build a tool_call object for the mcp_client
                tool_call = SimpleNamespace(
                    function=SimpleNamespace(name=tool_name, arguments=json.dumps(args, ensure_ascii=False)),
                    id=f"call_{tool_name}",
                )
                call_result = await mcp_client.call_openai_tool(
                    session=mcp_server,
                    openai_tool=tool_call,
                )
            elif isinstance(mcp_server, MCPServer):
                # Direct call for MCPServer
                call_result = await mcp_server.call_tool(tool_name, args)
            else:
                return f"Error: Unsupported MCP server type for '{tool_name}'."

            # Extract content from result
            if call_result.isError:
                return f"Error calling MCP tool '{tool_name}': {call_result}"

            content_parts = []
            for content in call_result.content or []:
                if content.type == "text":
                    content_parts.append(content.text)

            return "\n".join(content_parts) if content_parts else "No output from MCP tool"

        except Exception as e:
            return f"Error calling MCP tool '{tool_name}': {str(e)}"

    @requires_license("agent")
    async def __call__(
            self,
            dialog_or_prompt: Dialog | str,
            scratchpad: Scratchpad | None = None,
            observer: Observer | None = None,
    ) -> AgentResponse:
        """Execute the agent with a dialog or prompt.

        :param dialog_or_prompt: Dialog instance or string prompt.
        :param scratchpad: Scratchpad for storing session state. Uses default if None.
        :param observer: Observer for monitoring agent execution. Uses default if None.
        :return: AgentResponse with finish reason, content, and optional agent handoff.
        """
        if scratchpad is None:
            scratchpad = Scratchpad.instance()

        if observer is None:
            observer = Observer.instance()

        _dialog = (
            dialog_or_prompt
            if isinstance(dialog_or_prompt, Dialog)
            else Dialog.instance() + str(dialog_or_prompt)
        )

        agent_response = AgentResponse(agent=self)

        try:
            import litellm
            from litellm import acompletion

            await observer.acall(self.name, category="start", agent=self, dialog=_dialog)

            # Build system prompt
            system_prompt = (
                self.instructions(scratchpad)
                if callable(self.instructions)
                else self.instructions
            )

            # Create messages
            messages = [s_message(system_prompt)] if system_prompt else []
            messages.extend(_dialog)

            # Build tools from local functions and MCP servers
            local_tools = self._build_local_tools()
            local_names = set(self._functions_dict.keys())
            mcp_names = set(self._tools_dict.keys())
            collisions = local_names & mcp_names
            if collisions:
                logger.warning(
                    f"Tool name collision: {collisions}. Local functions will shadow MCP tools."
                )
            # Filter out MCP tools that collide with local functions so the
            # LLM receives unique tool names matching the dispatch preference.
            mcp_tools = [
                t for t in self._tools_list
                if t["function"]["name"] not in collisions
            ] if collisions else self._tools_list
            all_tools = local_tools + mcp_tools

            # Handle additional tools passed via params
            if "tools" in self.params:
                all_tools = all_tools + self.params["tools"]

            # Drop any parameters that are not supported by the model.
            supported_params = litellm.get_supported_openai_params(self.model) or []
            supported_params = supported_params + ["api_base", "api_key", "api_version"]
            filtered_params = {
                k: v for k, v in self.params.items()
                if k in supported_params and k != "tools"
            }

            params = {
                "model": self.model,
                "messages": messages,
                "tools": all_tools or None,
                "drop_params": True,
                "n": 1,
                **filtered_params,
            }
            params = self.parameters_callable(params)
            # Call the model
            comp_resp = await acompletion(**params)

            # Process response
            for choice in comp_resp.choices:
                agent_response.finish_reason = choice.finish_reason
                choice_message = choice.message

                # Add model response to dialog
                _dialog += choice_message
                await observer.acall(choice_message.content or "", category="content")
                agent_response.content = choice_message.content

                # Process tool calls
                for tool_call in choice_message.tool_calls or []:
                    await observer.acall(
                        f"{tool_call.function.name}({tool_call.function.arguments})",
                        category="function",
                        func_name=tool_call.function.name,
                    )

                    # Determine if it's a local function or MCP tool
                    tool_name = tool_call.function.name
                    args = json.loads(tool_call.function.arguments)

                    if tool_name in self._functions_dict:
                        # Call local function
                        content = await self._call_local_function(
                            tool_name,
                            args,
                            scratchpad,
                            agent_response,
                        )
                    elif tool_name in self._tools_dict:
                        # Call MCP tool
                        content = await self._call_mcp_tool(tool_name, args)
                    else:
                        content = f"Error: Tool '{tool_name}' not found in local or MCP tools."

                    await observer.acall(content, category="return")

                    # Add a tool result to the dialog
                    _dialog += t_message(content, tool_name, tool_call.id)

                break  # Process first choice only

            # Update messages
            self.messages = list(_dialog)

        finally:
            await observer.acall(self.name, category="end", agent=self)

        return agent_response
