"""Core Agent Kit — full agentic stack with orchestrator + sub-agent dispatch.

Extends ``agent_kit`` with a built-in sub-agent dispatch engine.  Define
sub-agent configs with ``sub_agent()``, pass them into ``core_agent_kit()``,
and the kit wires up parallel dispatch, observer events, and ephemeral
sub-agent lifecycles automatically.

The distinction:

- **agent_kit** — single agent (UAgent + MAO + Scratchpad)
- **core_agent_kit** — orchestrator + sub-agent dispatch engine + everything
  from agent_kit.  This is the production-grade pattern.

Usage::

    from kits.core_agent import core_agent_kit, sub_agent

    # Define sub-agent specializations (domain-specific)
    SUB_AGENTS = {
        "temperature": sub_agent(
            instructions="You are a temperature specialist...",
            tools=[query_noaa],
        ),
        "alerts": sub_agent(
            instructions="You are an alerts specialist...",
            tools=[query_alerts],
        ),
    }

    # Build session — dispatch tool is auto-generated and wired in
    session = await core_agent_kit(
        model="openai/gpt-4.1",
        instructions=SYSTEM_PROMPT,
        tools=DIRECT_TOOLS,
        sub_agents=SUB_AGENTS,
        dialog=dialog,
        observer=observer,
    )

Or bring your own dispatch tool with a domain-specific signature::

    session = await core_agent_kit(
        ...,
        sub_agents=SUB_AGENTS,
        dispatch_tool=my_custom_dispatch_fn,
    )
"""

import asyncio

from gait import UAgent
from gait.dialog import DialogInMemory
from gait.scratchpad import Scratchpad
from gait.observer import Observer

from .agent import agent_kit, teardown_session


# ── Sub-agent config ───────────────────────────────────────────────────────

def sub_agent(instructions, tools, max_iterations=5):
    """Create a sub-agent configuration.

    :param instructions: System prompt for this sub-agent.
    :param tools: List of tool functions the sub-agent can call.
    :param max_iterations: Max agent loop iterations (default 5).
    :return: Config dict suitable for ``core_agent_kit(sub_agents=...)``.
    """
    return {
        "instructions": instructions,
        "tools": tools,
        "max_iterations": max_iterations,
    }


# ── Sub-agent execution engine ─────────────────────────────────────────────

async def run_sub_agent(task_name, config, context, model, observer=None):
    """Run a single sub-agent with an ephemeral dialog.

    Creates a temporary UAgent, runs it against the given context,
    and returns the result string.  The sub-agent's state is fully
    discarded after execution.

    :param task_name: Name identifier for this sub-agent task.
    :param config: Sub-agent config dict from ``sub_agent()``.
    :param context: The prompt/context string to send to the sub-agent.
    :param model: LLM model identifier.
    :param observer: Optional observer for dispatch event tracking.
    :return: Result string prefixed with ``[TASK_NAME]``.
    """
    if observer:
        await observer.acall(
            f"Spawning sub-agent: {task_name}",
            category="dispatch",
        )

    agent = UAgent(
        model=model,
        name=f"sub_{task_name}",
        instructions=config["instructions"],
        functions=config["tools"],
        temperature=0.0,
    )

    prompt = context
    max_iter = config.get("max_iterations", 5)

    async with agent:
        dialog = DialogInMemory()
        scratchpad = Scratchpad.instance()
        agent_observer = Observer.instance()

        for _ in range(max_iter):
            response = await agent(dialog + prompt, scratchpad, agent_observer)
            if response.finish_reason == "stop" and response.content:
                if observer:
                    await observer.acall(
                        f"Sub-agent {task_name} completed: {response.content[:100]}",
                        category="dispatch",
                    )
                return f"[{task_name.upper()}] {response.content}"
            prompt = ""
            dialog = DialogInMemory(messages=agent.messages)

    if observer:
        await observer.acall(
            f"Sub-agent {task_name} failed to produce result",
            category="dispatch",
        )
    return f"[{task_name.upper()}] Unable to retrieve data."


async def run_sub_agents(sub_agents, task_names, context, model, observer=None):
    """Run multiple sub-agents in parallel and return combined results.

    This is the generic dispatch engine.  It spawns one sub-agent per
    task name, runs them concurrently via ``asyncio.gather``, and
    collects the results.

    :param sub_agents: Dict of task_name -> config from ``sub_agent()``.
    :param task_names: List of task names to dispatch.
    :param context: Prompt/context string sent to each sub-agent.
    :param model: LLM model identifier.
    :param observer: Optional observer for dispatch events.
    :return: List of result strings (one per task).
    """
    valid_tasks = [t for t in task_names if t in sub_agents]
    if not valid_tasks:
        return [f"No valid tasks. Available: {', '.join(sub_agents.keys())}"]

    if observer:
        await observer.acall(
            f"Dispatching {len(valid_tasks)} sub-agents: {', '.join(valid_tasks)}",
            category="dispatch",
        )

    results = await asyncio.gather(
        *[
            run_sub_agent(task, sub_agents[task], context, model, observer)
            for task in valid_tasks
        ],
        return_exceptions=True,
    )

    output = []
    for task, result in zip(valid_tasks, results):
        if isinstance(result, Exception):
            output.append(f"[{task.upper()}] Error: {result}")
        else:
            output.append(str(result))

    if observer:
        await observer.acall(
            f"All {len(valid_tasks)} sub-agents completed",
            category="dispatch",
        )

    return output


# ── Dispatch tool generator ────────────────────────────────────────────────

def make_dispatch_tool(sub_agents, model, observer_ref):
    """Generate a dispatch tool function from sub-agent configs.

    The generated tool has a generic signature that works with any
    domain.  For domain-specific signatures (e.g. lat/lon params),
    create your own tool that calls ``run_sub_agents()`` and pass it
    as ``dispatch_tool`` to ``core_agent_kit()``.

    :param sub_agents: Dict of task_name -> config.
    :param model: LLM model identifier.
    :param observer_ref: Mutable dict with key ``'observer'``.
    :return: An async tool function for the orchestrator.
    """
    available = ", ".join(sub_agents.keys())

    async def dispatch_agents(
        context: str,
        tasks: str = available,
    ) -> str:
        """Dispatch specialized sub-agents in parallel for comprehensive analysis.

        :param context: Full query context with location and details needed
        :param tasks: Comma-separated sub-agent tasks to run
        :return: Combined results from all dispatched sub-agents
        """
        task_list = [t.strip() for t in tasks.split(",") if t.strip()]
        obs = observer_ref.get("observer")
        results = await run_sub_agents(sub_agents, task_list, context, model, obs)
        return "\n\n".join(results)

    return dispatch_agents


# ── Core Agent Kit ─────────────────────────────────────────────────────────

async def core_agent_kit(
    model,
    instructions,
    tools,
    sub_agents=None,
    dispatch_tool=None,
    name="Agent",
    temperature=0.0,
    dialog=None,
    observer=None,
    scratchpad=None,
    components=None,
):
    """Create a full agent session with orchestrator + sub-agent dispatch.

    Composes ``agent_kit`` with a dispatch engine.  If ``sub_agents``
    is provided, a dispatch tool is auto-generated (or use your own
    via ``dispatch_tool``).  The observer is shared with sub-agents
    automatically.

    :param model: LLM model identifier.
    :param instructions: System prompt for the orchestrator agent.
    :param tools: List of tool functions for the orchestrator.
    :param sub_agents: Optional dict of task_name -> ``sub_agent()`` config.
        When provided, enables multi-agent dispatch.
    :param dispatch_tool: Optional custom dispatch tool function.
        If None and sub_agents is provided, one is auto-generated.
        If you need a domain-specific signature (e.g. lat/lon params),
        create a function that calls ``run_sub_agents()`` and pass it here.
    :param name: Agent display name.
    :param temperature: LLM sampling temperature.
    :param dialog: Dialog instance (e.g. from ``memory_kit()``).
    :param observer: Observer instance (e.g. from ``observation_kit()``).
    :param scratchpad: Scratchpad instance.
    :param components: GAIT component descriptions for observer.
    :return: Session dict with ``'agent'``, ``'mao'``, ``'observer'``,
        and ``'sub_agents'`` keys.
    """
    # Mutable ref so the dispatch tool always sees the current observer
    observer_ref = {"observer": observer}

    all_tools = list(tools)

    if sub_agents:
        if dispatch_tool is None:
            dispatch_tool = make_dispatch_tool(sub_agents, model, observer_ref)
        all_tools.append(dispatch_tool)

    session = await agent_kit(
        model=model,
        name=name,
        instructions=instructions,
        tools=all_tools,
        temperature=temperature,
        dialog=dialog,
        observer=observer,
        scratchpad=scratchpad,
        components=components,
    )

    # Keep observer_ref in sync (agent_kit may have set it)
    observer_ref["observer"] = session.get("observer")

    # Attach sub_agents to session for introspection
    session["sub_agents"] = sub_agents or {}

    return session
