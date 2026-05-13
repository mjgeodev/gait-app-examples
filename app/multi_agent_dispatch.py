"""
Multi-Agent Dispatch — parallel sub-agent execution for complex weather queries.

The orchestrator (main UAgent) calls `dispatch_weather_agents` as a tool.
This function spins up specialized sub-agents in parallel, each with a focused
mission and its own ephemeral dialog. Results are collected and returned as a
combined report.

Architecture:
    Orchestrator (TimeWeatherAgent)
        │
        ├── calls dispatch_weather_agents(location, tasks)
        │
        ├── Sub-Agent: temperature  ──→ queries surface_obs
        ├── Sub-Agent: alerts       ──→ queries WWA
        ├── Sub-Agent: severe       ──→ queries SPC outlooks
        ├── Sub-Agent: wind         ──→ queries surface_obs wind fields
        └── Sub-Agent: forecast     ──→ queries CPC / precipitation
        │
        └── Returns combined results to orchestrator
"""

import asyncio
import os
import sys
from pathlib import Path

from gait import UAgent
from gait.dialog import DialogInMemory
from gait.scratchpad import Scratchpad
from gait.observer import Observer

# Import tools that sub-agents will use
from noaa_query_tool import query_noaa_mapserver, list_noaa_mapserver_layers
from wwa_tools import query_active_alerts, query_current_warnings
from weather_outlook_tools import query_spc_outlooks, query_spc_day1_outlook
from cpc_outlook_tools import (
    query_cpc_6_10_day_outlook,
    query_cpc_temperature_outlook,
    query_cpc_precipitation_outlook,
)
from time_tools import get_current_time

MODEL = os.environ.get("TIME_AGENT_MODEL", "openai/gpt-4.1")

# Module-level observer reference — set by main.py when session is created
_session_observer = None


def set_observer(observer):
    """Set the module-level observer so dispatch can emit log events."""
    global _session_observer
    _session_observer = observer

# ── Sub-agent definitions ─────────────────────────────────────────────────

_AGENT_CONFIGS = {
    "temperature": {
        "instructions": (
            "You are a temperature specialist. Query the surface observations "
            "to get the current temperature at the given location. "
            "Use service: https://mapservices.weather.noaa.gov/vector/rest/services/obs/surface_obs/MapServer "
            "Layer 30, buffer_miles=50. Return the temperature in °F and the station name. "
            "If no data, say 'No temperature data available'."
        ),
        "functions": [query_noaa_mapserver],
    },
    "alerts": {
        "instructions": (
            "You are a weather alerts specialist. Query active watches, warnings, "
            "and advisories for the given location. "
            "Use service: https://mapservices.weather.noaa.gov/eventdriven/rest/services/WWA/watch_warn_adv/MapServer "
            "Layer 1 (all advisories), buffer_miles=0. "
            "List any active alerts with their type and severity. "
            "If none, say 'No active alerts'."
        ),
        "functions": [query_active_alerts, query_noaa_mapserver],
    },
    "severe": {
        "instructions": (
            "You are a severe weather specialist. Check if there are any active "
            "severe weather outlooks (tornado, hail, wind, categorical risk) "
            "for the given location. "
            "Use service: https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/SPC_wx_outlks/MapServer "
            "Check Day 1 categorical (layers 1-3). "
            "Report the risk level. If no outlook coverage, say 'No severe weather risk'."
        ),
        "functions": [query_spc_day1_outlook, query_noaa_mapserver],
    },
    "wind": {
        "instructions": (
            "You are a wind conditions specialist. Query surface observations "
            "for wind speed and direction at the given location. "
            "Use service: https://mapservices.weather.noaa.gov/vector/rest/services/obs/surface_obs/MapServer "
            "Layer 30, buffer_miles=50, out_fields='windSpeed,windDir,windGust,stationName'. "
            "Report wind speed (knots), direction, and gusts if present. "
            "If no data, say 'No wind data available'."
        ),
        "functions": [query_noaa_mapserver],
    },
    "forecast": {
        "instructions": (
            "You are a forecast outlook specialist. Check the CPC 6-10 day "
            "temperature and precipitation outlook for the given location. "
            "Report whether above/below normal temperature and precipitation are expected. "
            "If no outlook covers the location, say 'No extended outlook available'."
        ),
        "functions": [query_cpc_temperature_outlook, query_cpc_precipitation_outlook, query_noaa_mapserver],
    },
}


async def _run_sub_agent(task_name: str, location: str, latitude: float, longitude: float) -> str:
    """Run a single sub-agent with its own ephemeral dialog."""
    config = _AGENT_CONFIGS.get(task_name)
    if not config:
        return f"[{task_name}] Unknown task type."

    obs = _session_observer

    if obs:
        await obs.acall(
            f"Spawning sub-agent: {task_name} for {location}",
            category="dispatch",
        )

    agent = UAgent(
        model=MODEL,
        name=f"sub_{task_name}",
        instructions=config["instructions"],
        functions=config["functions"],
        temperature=0.0,
    )

    prompt = (
        f"Location: {location} (latitude={latitude}, longitude={longitude}). "
        f"Get the {task_name} data now. Be concise — 2-3 sentences max."
    )

    async with agent:
        dialog = DialogInMemory()
        scratchpad = Scratchpad.instance()
        observer = Observer.instance()

        # Run for up to 5 iterations (tool call + response)
        for _ in range(5):
            response = await agent(dialog + prompt, scratchpad, observer)
            if response.finish_reason == "stop" and response.content:
                if obs:
                    await obs.acall(
                        f"Sub-agent {task_name} completed: {response.content[:100]}",
                        category="dispatch",
                    )
                return f"[{task_name.upper()}] {response.content}"
            # If tool_calls, the agent loop continues with updated dialog
            prompt = ""  # Don't re-add the prompt on subsequent iterations
            dialog = DialogInMemory(messages=agent.messages)

    if obs:
        await obs.acall(f"Sub-agent {task_name} failed to produce result", category="dispatch")
    return f"[{task_name.upper()}] Unable to retrieve data."


async def dispatch_weather_agents(
    location: str,
    latitude: float,
    longitude: float,
    tasks: str = "temperature,alerts,severe,wind",
) -> str:
    """Dispatch multiple specialized weather sub-agents in parallel.

    Each sub-agent gets its own isolated context and tools, runs independently,
    and returns a focused result. All agents execute concurrently for speed.

    :param location: Human-readable location name, e.g. Miami FL
    :param latitude: Latitude of the location
    :param longitude: Longitude of the location
    :param tasks: Comma-separated list of tasks. Options are temperature, alerts, severe, wind, forecast
    :return: Combined weather briefing from all sub-agents.
    """
    task_list = [t.strip() for t in tasks.split(",") if t.strip() in _AGENT_CONFIGS]

    if not task_list:
        return "No valid tasks specified. Available: temperature, alerts, severe, wind, forecast"

    obs = _session_observer
    if obs:
        await obs.acall(
            f"Dispatching {len(task_list)} sub-agents for {location}: {', '.join(task_list)}",
            category="dispatch",
        )

    # Run all sub-agents in parallel
    results = await asyncio.gather(
        *[_run_sub_agent(task, location, latitude, longitude) for task in task_list],
        return_exceptions=True,
    )

    # Format results
    output_parts = [f"Weather briefing for {location} ({latitude}, {longitude}):"]
    for task, result in zip(task_list, results):
        if isinstance(result, Exception):
            output_parts.append(f"[{task.upper()}] Error: {result}")
        else:
            output_parts.append(str(result))

    if obs:
        await obs.acall(
            f"All {len(task_list)} sub-agents completed for {location}",
            category="dispatch",
        )

    return "\n\n".join(output_parts)


# Export for use as a tool in the orchestrator
DISPATCH_TOOLS = [dispatch_weather_agents]
