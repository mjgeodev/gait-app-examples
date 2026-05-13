# Detroit Health Policy Copilot

An agentic research assistant for **Mayor and City Council decision support**, built on the [Generative AI Toolkit (GAIT)](../gen-ai-toolkit/README.md). The Copilot queries 8 Detroit public health datasets in real time, orchestrates specialist sub-agents in parallel, and presents evidence-based policy analysis through a branded Gradio chat interface.

---

## What It Does

- **Answers health-policy questions** grounded in live Detroit open data (ArcGIS FeatureServer).
- **Runs specialist sub-agents in parallel** — access gaps, disease burden, environmental exposures, and cross-source synthesis — then merges their findings into a single executive-ready response.
- **Traces every data source** queried during a turn and displays provenance cards in a side panel so leadership can verify claims.
- **Generates contextual follow-up suggestions** after each response using a lightweight LLM call, guiding users down data exploration paths the system can actually answer.
- **Provides skill-based query guidance** — the agent can look up dataset-specific skill files for field names, valid values, and query patterns before constructing queries.

---

## Architecture

```
main.py                          Entry point — path setup, config, Gradio UI
│
├── detroit_kits/                Detroit-specific kit modules
│   ├── theme.py                 Brand CSS, Gradio theme, header HTML, Enter-to-send JS
│   ├── agents.py                4 specialist sub-agents + dispatch tool + tools assembly
│   ├── session.py               Gradio event handlers + agent session lifecycle
│   ├── suggestions.py           LLM-powered follow-up suggestions + starter chips
│   └── sources.py               Source trace → styled HTML cards for the side panel
│
├── detroit_data_tools.py        ArcGIS query engine — 8 datasets, source tracing, retry logic
├── skill_lookup.py              Skill file discovery + keyword-scored retrieval
├── skills/                      Per-dataset SKILL.md files (schema, valid values, query patterns)
│
├── app/kits/                    Shared GAIT kit modules (reusable across apps)
│   ├── core_agent.py            Orchestrator kit — sub-agent dispatch via asyncio.gather
│   ├── agent.py                 Agent session factory — UAgent + MAO + Scratchpad
│   ├── memory.py                Conversation memory — DialogSummarizing with auto-compression
│   └── observation.py           Observability — event stream, tool tracking, HTML logs
│
└── gen-ai-toolkit/src/gait/     GAIT framework (MAO, UAgent, Dialog, Observer, ParamsFactory)
```

---

## GAIT Toolkit Components Used

The Detroit app builds on these core GAIT framework primitives:

| Component | What It Is | How Detroit Uses It |
|---|---|---|
| **UAgent** | Unified LLM agent with local function + MCP tool calling | Each sub-agent and the main orchestrator are UAgent instances |
| **MAO** | Multi-Agent Orchestrator — iteration loop with termination control | Drives the agent turn: iterate until the LLM says "stop" or max iterations reached |
| **DialogSummarizing** | Conversation memory with auto-summarization when context grows large | Preserves multi-turn context without blowing up the token budget |
| **Observer / ObserverConsole** | Event stream for agent activity (tool calls, iterations, content) | Powers the "Agent Observability" side panel and terminal logs |
| **ParamsFactory** | Auth/parameter injection for LLM calls (Copilot OAuth, Azure AD) | All LLM calls route through the Copilot enterprise proxy via `CopilotParamsFactory` |
| **function_to_tool** | Converts Python callables into OpenAI tool schema | Every Detroit data tool and skill lookup function is registered this way |
| **Scratchpad** | Ephemeral agent working memory within a single turn | Available to the orchestrator for intermediate reasoning |

---

## Kit Modules

### detroit_kits/ — Detroit-Specific

#### `theme.py` — Visual Identity
Centralizes the City of Detroit brand: Spirit Green / City Green / Rise Blue palette, Montserrat + Roboto typography, header with city logo, suggestion chip styling, and an Enter-to-send JS snippet. Everything visual lives here so styling never bleeds into logic.

**Exports:** `DETROIT_THEME`, `APP_CSS`, `HEADER_HTML`, `ENTER_TO_SEND_JS`

#### `agents.py` — Sub-Agent Orchestration
Defines 4 specialist sub-agents, each with a focused instruction set and tool subset:

| Sub-Agent | Domain | Tools |
|---|---|---|
| **access** | Healthcare access gaps | Medically underserved, school health centers, FQHCs, school locations |
| **outcomes** | Disease burden | Hospitalizations, communicable disease |
| **environment** | Environmental exposures | Air quality, school water testing |
| **synthesis** | Cross-source policy recommendations | All tools |

The `dispatch_health_research` tool fans out a research question to relevant sub-agents in parallel (via `asyncio.gather`), collects their findings, and returns a merged brief to the orchestrator.

**Exports:** `build_sub_agents()`, `make_dispatch()`, `build_all_tools()`

#### `session.py` — Event Handler Factory
Creates Gradio event handlers as closures with all agent config baked in. Manages the full per-turn lifecycle:

1. Reset source trace → run agent via `run_with_memory()` → collect trace
2. Render source cards → generate follow-up suggestions → refresh starter chips
3. Return all updated Gradio component values

Lazy-creates the agent session (UAgent + MAO + Observer + Dialog) on first user message.

**Exports:** `make_handlers()` → `(run_agent, clear_all, set_starter_text)`

#### `suggestions.py` — Dynamic Follow-Up Engine
Generates contextual "Suggested Next Steps" and refreshes the 4 starter button chips after each turn. Uses a lightweight LLM call with a policy-advisor system prompt and few-shot examples from a seed catalog. Falls back to deterministic seed rotation if the LLM call fails.

Key design rules enforced:
- Questions use plain policy-friendly language (no database column names)
- Never suggests geographic filtering on citywide-only datasets
- Prefers drill-down paths and cross-dataset connections

**Exports:** `generate_suggestions()`, `generate_starters()`, `append_suggestions_to_reply()`, `DEFAULT_STARTERS`

#### `sources.py` — Source Provenance Cards
Renders the "Sources Queried" side panel from per-turn trace entries. Each card shows dataset name, status badge (success / no data / error), record count, WHERE clause used, and a link to the ArcGIS REST service.

**Exports:** `render_sources_html()`

---

### app/kits/ — Shared GAIT Kits (Reusable)

These kits are framework-level building blocks shared across GAIT apps. The Detroit app imports them but does not modify them.

#### `core_agent.py` — Orchestrator Kit
Extends the base agent kit with parallel sub-agent dispatch. Provides `sub_agent()` (config factory), `run_sub_agents()` (parallel execution via `asyncio.gather`), and `make_dispatch_tool()` (generic dispatch tool generator). Each sub-agent runs as an ephemeral UAgent — created, executed, and torn down within a single dispatch call.

#### `agent.py` — Agent Session Factory
Bundles UAgent + MAO + Scratchpad into a session dictionary. Registers tools and components on the observer for introspection. Provides `teardown_session()` for cleanup.

#### `memory.py` — Conversation Memory Kit
Wraps GAIT's `DialogSummarizing` with an auto-compression lifecycle. `run_with_memory()` is the main execution function: it ensures the dialog exists, runs the MAO iteration loop, and returns the assistant's reply.

#### `observation.py` — Observability Kit
`ObserverKit` wraps multiple GAIT observers, tracks tool calls and component usage, and produces both plain-text and styled HTML logs. Event categories (start, iteration, function call, content, error) are color-coded for the Agent Observability panel.

---

## Data Sources

All datasets are queried live from Detroit's ArcGIS FeatureServer (`services2.arcgis.com`).

| Dataset ID | Name | Scope | Key Fields |
|---|---|---|---|
| `air_quality` | Air Quality Station Readings | Per-station | Station name, PM2.5/PM10 values, AQI, level of concern |
| `medically_underserved` | Medically Underserved Areas | Per-census tract | Service area, designation type, index score |
| `hospitalizations` | Leading Diagnoses for Hospitalizations | Citywide only | Diagnosis, hospitalization count/rate, avg length of stay |
| `communicable_disease` | Confirmed Communicable Disease by Quarter | Citywide only | Disease name, total cases, 5-quarter rolling average |
| `school_water_testing` | School Water Testing Results | Per-school | School name, status (acceptable/elevated/did not participate) |
| `school_health_centers` | School-Based Health Centers | Per-site | Site name, center type, sponsor, state funding |
| `federally_qualified_health_centers` | Federally Qualified Health Centers | Per-center | Center name, council district, ZIP code |
| `school_locations` | Primary and Secondary Schools | Per-school | School name, type (LEA/PSA/nonpublic), grades, status |

---

## Running

```bash
# From the workspace root
python "detroit health app/main.py"
```

The app launches on **http://127.0.0.1:7860**.

### Requirements
- Python 3.10+
- `gradio`, `litellm` (installed in the workspace venv)
- GAIT toolkit (`gen-ai-toolkit/src/gait`) on `sys.path` (handled automatically by `main.py`)
- A valid `COPILOT_OAUTH_TOKEN` in `gen-ai-toolkit/copilot/.env` or as an environment variable

### Environment Variables

| Variable | Default | Purpose |
|---|---|---|
| `DETROIT_HEALTH_MODEL` | `openai/gpt-4.1` | LLM model for the orchestrator and sub-agents |
| `GAIT_PARAMS_FACTORY` | `copilot_params.CopilotParamsFactory` | Auth factory for LLM API calls |
| `COPILOT_OAUTH_TOKEN` | *(from .env)* | Enterprise Copilot OAuth token |

---

## UI Layout

```
┌─────────────────────────────────────────────────────────────────┐
│  [City of Detroit Logo]  Detroit Health Policy Copilot           │
│                          Agentic research · Mayor & City Council │
├────────────────────────────────────┬────────────────────────────┤
│                                    │  ┌──────────────────────┐ │
│  Chat Transcript (scrollable)      │  │ Sources Queried      │ │
│                                    │  │  [source cards...]   │ │
│  ┌──────────┐ ┌──────────┐        │  ├──────────────────────┤ │
│  │ Starter 1│ │ Starter 2│        │  │ Agent Observability  │ │
│  ├──────────┤ ├──────────┤        │  │  [event log...]      │ │
│  │ Starter 3│ │ Starter 4│        │  └──────────────────────┘ │
│  └──────────┘ └──────────┘        │                            │
│  ┌─────────────────┐ [Send][Clear]│                            │
│  │ Ask a question…  │              │                            │
│  └─────────────────┘              │                            │
└────────────────────────────────────┴────────────────────────────┘
```
