"""GAIT Kits — reusable component bundles.

A kit is a bundling pattern that assembles GAIT components (Dialog,
Observer, Scratchpad, etc.) into a ready-to-use configuration. Import
a kit, call its factory function, and get a working pattern.
"""

from .memory import memory_kit, ensure_memory_dialog, run_with_memory
from .observation import observation_kit, ObserverKit, CATEGORIES
from .agent import agent_kit, teardown_session, DEFAULT_COMPONENTS
from .core_agent import core_agent_kit, sub_agent, run_sub_agents, make_dispatch_tool

__all__ = [
    "memory_kit",
    "ensure_memory_dialog",
    "run_with_memory",
    "observation_kit",
    "ObserverKit",
    "CATEGORIES",
    "agent_kit",
    "teardown_session",
    "DEFAULT_COMPONENTS",
    "core_agent_kit",
    "sub_agent",
    "run_sub_agents",
    "make_dispatch_tool",
]
