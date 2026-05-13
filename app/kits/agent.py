"""Agent Kit — core agentic components assembled into a ready-to-run session.

Bundles UAgent, MAO, Scratchpad, tool registration, system prompt, and
multi-agent dispatch wiring.  Plug memory and observation kits onto
this to get a fully instrumented agent.

Usage (standalone — minimal)::

    from kits.agent import agent_kit

    session = await agent_kit(
        model="openai/gpt-4.1",
        instructions="You are a helpful assistant.",
        tools=[my_tool_a, my_tool_b],
    )
    mao = session["mao"]

Usage (composed with memory + observation kits)::

    from kits.agent import agent_kit
    from kits.memory import memory_kit
    from kits.observation import observation_kit

    observer = observation_kit("console", tools=ALL_TOOLS, components=COMPONENTS)
    dialog   = memory_kit("openai/gpt-4.1")
    session  = await agent_kit(
        model="openai/gpt-4.1",
        instructions=SYSTEM_PROMPT,
        tools=ALL_TOOLS,
        dialog=dialog,
        observer=observer,
    )
"""

from gait import UAgent, MAO
from gait.scratchpad import Scratchpad


# ── Default GAIT component descriptions ───────────────────────────────────
DEFAULT_COMPONENTS = {
    "MAO": "Multi-Agent Orchestrator — manages the agent iteration loop and termination",
    "UAgent": "Universal Agent — LLM wrapper with tool-calling and function execution",
    "Dialog": "Conversation memory — accumulates user/assistant/tool messages across turns",
    "Observer": "Event stream — captures all lifecycle events for monitoring",
}


async def agent_kit(
    model,
    instructions,
    tools,
    name="Agent",
    temperature=0.0,
    dialog=None,
    observer=None,
    scratchpad=None,
    dispatch_module=None,
    components=None,
):
    """Create a fully wired agent session with MAO orchestration.

    Returns a session dict containing the live agent, MAO, observer, and
    any dispatch wiring — everything needed to run ``run_with_memory()``.

    :param model: LLM model identifier (e.g. ``'openai/gpt-4.1'``).
    :param instructions: System prompt string for the agent.
    :param tools: List of tool functions the agent can call.
    :param name: Agent display name (default ``'Agent'``).
    :param temperature: LLM sampling temperature (default ``0.0``).
    :param dialog: A Dialog instance (e.g. from ``memory_kit()``).
        If None, MAO uses its default DialogInMemory.
    :param observer: An Observer instance (e.g. from ``observation_kit()``).
        If None, MAO uses ObserverNoop.
    :param scratchpad: A Scratchpad instance.
        If None, creates a fresh ``Scratchpad.instance()``.
    :param dispatch_module: Optional module with a ``set_observer(obs)``
        function for sharing the observer with sub-agent dispatch.
        Pass the ``multi_agent_dispatch`` module to wire it up.
    :param components: Optional dict of GAIT component descriptions for
        observer registration.  Defaults to ``DEFAULT_COMPONENTS``.
    :return: Session dict with keys ``'agent'``, ``'mao'``, ``'observer'``.
    """
    if scratchpad is None:
        scratchpad = Scratchpad.instance()

    # Register components and tools on the observer if it supports it
    comp_desc = components or DEFAULT_COMPONENTS
    if observer is not None:
        if hasattr(observer, 'register_gait_components'):
            observer.register_gait_components(comp_desc)
        if hasattr(observer, 'register_tools'):
            observer.register_tools(tools)

    # Share observer with dispatch sub-agents
    if dispatch_module is not None and observer is not None:
        dispatch_module.set_observer(observer)

    agent = UAgent(
        model=model,
        name=name,
        instructions=instructions,
        functions=tools,
        temperature=temperature,
    )
    await agent.__aenter__()

    kwargs = {}
    if dialog is not None:
        kwargs["dialog"] = dialog
    if observer is not None:
        kwargs["observer"] = observer

    mao = MAO(agent, scratchpad=scratchpad, **kwargs)

    return {"agent": agent, "mao": mao, "observer": observer}


async def teardown_session(session):
    """Clean up a session created by ``agent_kit()``.

    Exits the agent's async context manager.

    :param session: The session dict returned by ``agent_kit()``.
    """
    if session and "agent" in session:
        await session["agent"].__aexit__(None, None, None)
