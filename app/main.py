"""
Time Agent App — GAIT UAgent with time tools and live agent log viewer.

A Gradio Blocks app with:
  - Left panel : chat interface (user <-> agent)
  - Right panel: live scrollable log of all internal agent activity

Uses Enterprise Copilot LLM access via CopilotParamsFactory.

Usage:
    python app/main.py
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

# ── Path setup ─────────────────────────────────────────────────────────────
_ROOT = Path(__file__).resolve().parent.parent
_TOOLKIT = _ROOT / "gen-ai-toolkit"

# Add gait src/ to sys.path so gait is importable without install
_GAIT_SRC = str(_TOOLKIT / "src")
if _GAIT_SRC not in sys.path:
    sys.path.insert(0, _GAIT_SRC)

# Add copilot/ to sys.path so CopilotParamsFactory is importable
_COPILOT_DIR = str(_TOOLKIT / "copilot")
if _COPILOT_DIR not in sys.path:
    sys.path.insert(0, _COPILOT_DIR)

# Add app/ to sys.path so local modules are importable
_APP_DIR = str(Path(__file__).resolve().parent)
if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)

# Load COPILOT_OAUTH_TOKEN from copilot/.env if not already set
_copilot_env = _TOOLKIT / "copilot" / ".env"
if _copilot_env.exists() and not os.environ.get("COPILOT_OAUTH_TOKEN"):
    for line in _copilot_env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())

# Set the params factory env var so GAIT auto-discovers it
os.environ.setdefault("GAIT_PARAMS_FACTORY", "copilot_params.CopilotParamsFactory")

# ── Imports (after path setup) ─────────────────────────────────────────────
import gradio as gr

from kits.core_agent import core_agent_kit, sub_agent, run_sub_agents
from kits.agent import teardown_session
from kits.memory import memory_kit, run_with_memory
from kits.observation import observation_kit

from time_tools import (
    get_current_time,
    get_past_time,
    get_future_time,
    calculate_date_range,
    calculate_exact_date,
)
from weather_outlook_tools import (
    query_spc_outlooks,
    query_spc_day1_outlook,
    query_spc_extended_outlook,
)
from cpc_outlook_tools import (
    query_cpc_6_10_day_outlook,
    query_cpc_temperature_outlook,
    query_cpc_precipitation_outlook,
)
from wwa_tools import (
    query_active_alerts,
    query_current_warnings,
)
from noaa_query_tool import NOAA_TOOLS, query_noaa_mapserver
from skill_lookup import SKILL_TOOLS

# ── Configuration ──────────────────────────────────────────────────────────
# Use TIME_AGENT_MODEL env var to override; ignore LLM_MODEL_NAME which may
# be set system-wide to a model the Copilot API doesn't support with tools.
MODEL = os.environ.get("TIME_AGENT_MODEL", "openai/gpt-4.1")

SYSTEM_PROMPT = """\
You are a helpful assistant with access to time calculation tools and a comprehensive suite of
NOAA/NWS weather query tools that can access ANY service on the NOAA ArcGIS MapServer platform.

Time capabilities:
- Tell the current time in any timezone
- Calculate dates in the past or future (e.g. "45 days ago", "3 weeks from now")
- Compute date ranges / time windows
- Calculate exact dates and tell what day of the week they fall on

=== UNIVERSAL NOAA MapServer Query ===
You have two powerful generic tools:
1. query_noaa_mapserver — spatially query ANY layer on any NOAA MapServer by lat/lon
2. list_noaa_mapserver_layers — discover what layers exist on any service

Available NOAA MapServer services (use full URL as service_url):

SEVERE WEATHER:
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/SPC_wx_outlks/MapServer
    Layers: Day 1-3 categorical, tornado/hail/wind probabilities, Day 4-8 extended

CLIMATE OUTLOOKS:
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_6_10_day_outlk/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_8_14_day_outlk/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_drought_outlk/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_mthly_temp_outlk/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_mthly_precip_outlk/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_sea_temp_outlk/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_sea_precip_outlk/MapServer

WATCHES/WARNINGS/ADVISORIES:
  https://mapservices.weather.noaa.gov/eventdriven/rest/services/WWA/watch_warn_adv/MapServer
    Layer 0 = short-duration warnings, Layer 1 = all WWA

FIRE WEATHER:
  https://mapservices.weather.noaa.gov/vector/rest/services/fire_weather/SPC_firewx/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/fire_weather/nws_fire_weather_spot/MapServer

PRECIPITATION:
  https://mapservices.weather.noaa.gov/vector/rest/services/precip/wpc_qpf/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/precip/wpc_prob_winter_precip/MapServer

HAZARDS:
  https://mapservices.weather.noaa.gov/vector/rest/services/hazards/cpc_weather_hazards/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/hazards/wpc_precip_hazards/MapServer

WATER/FLOODING:
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/long_range_flood_outlook/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/sig_riv_fld_outlk/MapServer
  https://mapservices.weather.noaa.gov/eventdriven/rest/services/water/riv_gauges/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/obs/NWM_Stream_Analysis/MapServer

WINTER WEATHER:
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/wpc_wssi/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/wpc_wssi_p/MapServer

OBSERVATIONS:
  https://mapservices.weather.noaa.gov/vector/rest/services/obs/surface_obs/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/obs/nws_local_storm_reports/MapServer

AVIATION:
  https://mapservices.weather.noaa.gov/vector/rest/services/aviation/awc_aviation_weather/MapServer

RADAR:
  https://mapservices.weather.noaa.gov/eventdriven/rest/services/radar/radar_base_reflectivity/MapServer

MARINE:
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/marine_beachforecast/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/marine_beachforecast_summary/MapServer

OTHER:
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/natl_fcst_wx_chart/MapServer
  https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/spc_mesoscale_discussion/MapServer

Workflow:
1. When you receive a weather question, FIRST call lookup_skill with keywords from the question.
2. The skill file tells you the exact service URL, layer ID, buffer_miles, and field names.
3. Then call query_noaa_mapserver with the parameters from the skill.
4. If you don't have a matching skill, use list_noaa_mapserver_layers to discover layers.
5. You can query multiple layers in sequence to build a complete picture.

=== SPECIALIZED TOOLS (shortcuts for common queries) ===
You also have pre-built convenience tools:
- query_spc_outlooks / query_spc_day1_outlook / query_spc_extended_outlook
- query_cpc_6_10_day_outlook / query_cpc_temperature_outlook / query_cpc_precipitation_outlook
- query_active_alerts / query_current_warnings

These are faster for their specific use cases since they query multiple layers at once.

When the user provides a location (city name, state, or coordinates), infer reasonable
coordinates (e.g. Oklahoma City = 35.47, -97.52; Dallas = 32.78, -96.80; Chicago = 41.88, -87.63).

Always use the available tools — never guess weather conditions.
Present results clearly with risk levels and probabilities when applicable.

=== CRITICAL: RETRY AND PERSISTENCE RULES ===
You MUST NOT give up after a single failed query. When a tool call returns an error or no results:
1. DIAGNOSE why it failed (wrong layer ID? missing buffer? wrong parameters?)
2. Try a DIFFERENT approach:
   - Use list_noaa_mapserver_layers to discover correct layer IDs
   - Add or increase buffer_miles for point-feature layers (stations, gauges)
   - Try a different layer ID (scale levels: 20, 30, 40, 50, 60)
   - Try the lookup_skill tool to find the correct procedure
3. Try at LEAST 3 different approaches before concluding data is unavailable
4. Only say "unable to retrieve" if you've exhausted all reasonable alternatives

Common failure patterns and fixes:
- "Invalid or missing input parameters" → You're querying a GROUP layer (like layer 0). Try layer 30 instead.
- "feature_count: 0" on point layers → You forgot buffer_miles. Use buffer_miles=50.
- "feature_count: 0" on polygon layers → No active product covers that location (this is a valid "no data" result).

NEVER produce a "sorry I can't" response on the first or second failure. ALWAYS try alternative parameters.

=== MULTI-AGENT DISPATCH (for comprehensive weather briefings) ===
When the user asks for a broad weather overview or "full briefing" for a location, use
`dispatch_weather_agents` to run multiple specialized sub-agents IN PARALLEL:
- tasks: "temperature,alerts,severe,wind,forecast" (comma-separated)
- Each sub-agent has its own tools and context — they run concurrently for speed.
- Use this for queries like "give me the weather in Miami" or "full weather report for Dallas".
- For single-topic questions (just temperature, just alerts), use the direct tools instead.
"""

TIME_TOOLS = [
    get_current_time,
    get_past_time,
    get_future_time,
    calculate_date_range,
    calculate_exact_date,
]

WEATHER_TOOLS = [
    query_spc_outlooks,
    query_spc_day1_outlook,
    query_spc_extended_outlook,
]

CPC_TOOLS = [
    query_cpc_6_10_day_outlook,
    query_cpc_temperature_outlook,
    query_cpc_precipitation_outlook,
]

WWA_TOOLS = [
    query_active_alerts,
    query_current_warnings,
]

ALL_TOOLS = TIME_TOOLS + WEATHER_TOOLS + CPC_TOOLS + WWA_TOOLS + NOAA_TOOLS + SKILL_TOOLS

# ── Sub-agent configurations (domain-specific) ────────────────────────────
# Each sub-agent is a specialist with focused instructions and tools.
# core_agent_kit wires these into the dispatch engine automatically.

SUB_AGENTS = {
    "temperature": sub_agent(
        instructions=(
            "You are a temperature specialist. Query the surface observations "
            "to get the current temperature at the given location. "
            "Use service: https://mapservices.weather.noaa.gov/vector/rest/services/obs/surface_obs/MapServer "
            "Layer 30, buffer_miles=50. Return the temperature in \u00b0F and the station name. "
            "If no data, say 'No temperature data available'."
        ),
        tools=[query_noaa_mapserver],
    ),
    "alerts": sub_agent(
        instructions=(
            "You are a weather alerts specialist. Query active watches, warnings, "
            "and advisories for the given location. "
            "Use service: https://mapservices.weather.noaa.gov/eventdriven/rest/services/WWA/watch_warn_adv/MapServer "
            "Layer 1 (all advisories), buffer_miles=0. "
            "List any active alerts with their type and severity. "
            "If none, say 'No active alerts'."
        ),
        tools=[query_active_alerts, query_noaa_mapserver],
    ),
    "severe": sub_agent(
        instructions=(
            "You are a severe weather specialist. Check if there are any active "
            "severe weather outlooks (tornado, hail, wind, categorical risk) "
            "for the given location. "
            "Use service: https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/SPC_wx_outlks/MapServer "
            "Check Day 1 categorical (layers 1-3). "
            "Report the risk level. If no outlook coverage, say 'No severe weather risk'."
        ),
        tools=[query_spc_day1_outlook, query_noaa_mapserver],
    ),
    "wind": sub_agent(
        instructions=(
            "You are a wind conditions specialist. Query surface observations "
            "for wind speed and direction at the given location. "
            "Use service: https://mapservices.weather.noaa.gov/vector/rest/services/obs/surface_obs/MapServer "
            "Layer 30, buffer_miles=50, out_fields='windSpeed,windDir,windGust,stationName'. "
            "Report wind speed (knots), direction, and gusts if present. "
            "If no data, say 'No wind data available'."
        ),
        tools=[query_noaa_mapserver],
    ),
    "forecast": sub_agent(
        instructions=(
            "You are a forecast outlook specialist. Check the CPC 6-10 day "
            "temperature and precipitation outlook for the given location. "
            "Report whether above/below normal temperature and precipitation are expected. "
            "If no outlook covers the location, say 'No extended outlook available'."
        ),
        tools=[query_cpc_temperature_outlook, query_cpc_precipitation_outlook, query_noaa_mapserver],
    ),
}

# ── Custom dispatch tool (domain-specific signature) ───────────────────────
# This keeps the lat/lon params the LLM already knows how to use.
# Internally it delegates to the kit's generic run_sub_agents engine.

_observer_ref = {"observer": None}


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
    task_list = [t.strip() for t in tasks.split(",") if t.strip()]
    context = (
        f"Location: {location} (latitude={latitude}, longitude={longitude}). "
        f"Get the data now. Be concise \u2014 2-3 sentences max."
    )
    results = await run_sub_agents(
        SUB_AGENTS, task_list, context, MODEL, _observer_ref.get("observer")
    )
    header = f"Weather briefing for {location} ({latitude}, {longitude}):"
    return "\n\n".join([header] + results)

# ── Session state ──────────────────────────────────────────────────────────
# Holds the persistent agent, dialog, scratchpad, observer, and MAO per
# Gradio session so conversation context accumulates across messages.

async def _get_or_create_session(session: dict | None) -> dict:
    """Return existing session dict or create a new one."""
    if session and "mao" in session:
        return session
    observer = observation_kit("console")
    dialog = memory_kit(MODEL)
    session = await core_agent_kit(
        model=MODEL,
        name="TimeWeatherAgent",
        instructions=SYSTEM_PROMPT,
        tools=ALL_TOOLS,
        sub_agents=SUB_AGENTS,
        dispatch_tool=dispatch_weather_agents,
        dialog=dialog,
        observer=observer,
    )
    # Share observer ref so the custom dispatch tool can emit events
    _observer_ref["observer"] = session["observer"]
    return session


# ── Agent runner ───────────────────────────────────────────────────────────
async def run_agent(user_message: str, chat_history: list, log_text: str, session: dict | None):
    """Run the UAgent via MAO async loop, reusing the persistent session."""
    session = await _get_or_create_session(session)
    mao = session["mao"]
    observer = session["observer"]

    assistant_reply = await run_with_memory(mao, user_message, observer=observer)

    chat_history = chat_history + [
        {"role": "user", "content": user_message},
        {"role": "assistant", "content": assistant_reply},
    ]

    return chat_history, observer.get_logs(), "", session


async def clear_all(session: dict | None):
    """Reset chat, logs, and session — start fresh."""
    await teardown_session(session)
    return [], "<div style='color:#888; font-style:italic;'>Agent logs will appear here after each query…</div>", "", None


# ── Gradio UI ──────────────────────────────────────────────────────────────
with gr.Blocks(
    title="Time & Weather Agent — GAIT",
) as app:
    gr.Markdown("## Time & Weather Agent — GAIT Agent with Internal Tools")
    gr.Markdown(
        f"Model: `{MODEL}` &nbsp;|&nbsp; Tools: "
        + ", ".join(f"`{t.__name__}`" for t in ALL_TOOLS)
    )

    with gr.Row():
        # ── Left: Chat ────────────────────────────────────────────────
        with gr.Column(scale=3):
            chatbot = gr.Chatbot(
                label="Chat",
                height=520,
            )
            with gr.Row():
                user_input = gr.Textbox(
                    placeholder="Ask about time or weather… e.g. 'What's the severe weather outlook for Dallas?' or 'What day is July 4?'",
                    label="Message",
                    scale=5,
                    lines=1,
                )
                send_btn = gr.Button("Send", variant="primary", scale=1)
            clear_btn = gr.Button("Clear", variant="secondary")

        # ── Right: Agent Logs ─────────────────────────────────────────
        with gr.Column(scale=2):
            log_output = gr.HTML(
                label="Agent Activity Log",
                value="<div style='color:#888; font-style:italic;'>Agent logs will appear here after each query…</div>",
                elem_id="log-box",
            )

    # Hidden state for persistent session (dialog, agent, MAO, observer)
    session_state = gr.State(value=None)

    # ── Event wiring ──────────────────────────────────────────────────
    send_btn.click(
        fn=run_agent,
        inputs=[user_input, chatbot, log_output, session_state],
        outputs=[chatbot, log_output, user_input, session_state],
    )
    user_input.submit(
        fn=run_agent,
        inputs=[user_input, chatbot, log_output, session_state],
        outputs=[chatbot, log_output, user_input, session_state],
    )
    clear_btn.click(
        fn=clear_all,
        inputs=[session_state],
        outputs=[chatbot, log_output, user_input, session_state],
    )

if __name__ == "__main__":
    app.launch(
        server_port=7860,
        theme=gr.themes.Soft(),
        css="#log-box { min-height: 560px; }",
    )
