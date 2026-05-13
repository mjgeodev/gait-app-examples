# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Generative AI Toolkit (G.AI.T)** - Python library for LLM-powered applications with agents, semantic routing, and spatial search (FEL system). License-gated core functionality (internal use). Version tracked in `src/gait/__version__.py`.

## Setup

```bash
# MacOS/Linux
git clone https://github.com/EsriPS/gen-ai-toolkit && cd gen-ai-toolkit
rm -rf .venv && uv venv --python=python3.13 --seed && source .venv/bin/activate
uv pip install -U . && uv pip install ".[dev]"  # dev for testing
```

**Windows with ArcGIS Pro:** Use `install-arcgis-35.bat` or `install-arcgis-36.bat`

**Optional extras:** `.[jupyter]`, `.[fastapi]`, `.[chroma]`, `.[postgres]`, `.[dspy]`, `.[duckdb]`, `.[cuda128]`, `.[mac-linux]`, `.[s3fs]`, `.[gcsfs]`, `.[adlfs]`, `.[felfs]`, `.[langfuse-litellm]`, `.[langfuse-operator]`

## Common Commands

```bash
# Verify installation
python -c "import gait; print(gait.__version__)"
python examples/00_diagnose_import.py

# Testing (pytest with pytest-asyncio)
pytest tests/ -v              # All tests
pytest tests/ -v -x           # Stop on first failure
pytest tests/test_monad.py -v # Specific file

# Build
python -m build                                              # Pure-Python wheel and sdist
GAIT_BUILD_BINARY=1 python -m build --wheel --no-isolation   # Platform binary wheel (Nuitka)
./build_wheels.sh                                            # Convenience: binary wheel
./build_wheels.sh --pure                                     # Convenience: pure wheel
uv pip install -e .           # Editable mode

# FastAPI server (from fastapi/ directory)
fastapi dev main.py --app app    # Development
fastapi run main.py --app app    # Production

# Code formatting (black, line-length=120)
uv pip install ".[dev]"        # Install dev dependencies (includes black)
black src/ tests/              # Format all source and test files
black --check src/ tests/      # Check without modifying
```

Black is configured in `pyproject.toml` (`[tool.black]`, line-length=120, target py313).

**Important:** Always run `black --check` on any modified `.py` files before considering a change complete. If files are not Black-compliant, run `black` to reformat them.

### CLI Entry Points

```bash
gait-token          # Token management (Azure AD token refresh)
gait-token-sim      # Token simulator server for local testing
gait-agent          # Interactive agent CLI (typer-based)
gait-migrate        # Migrate KB from old flat-file format to new folder structure
gait-package        # Package distribution via Nuitka compilation
```

## Architecture

### Directory Structure

```
src/gait/                    # Core library (~27 modules)
├── agent.py               # Stateless LLM agent with tools
├── u_agent.py             # Unified async agent (local + MCP tools)
├── agency.py              # Multi-agent orchestration
├── dialog.py              # Conversation history (stateful)
├── scratchpad.py          # Session storage (stateful)
├── observer.py            # Observability (ObserverBase + implementations)
├── task/                  # Background task management
├── flow/, fel/, router/, chat/, tools/
└── params_factory.py      # Dynamic parameter injection

src/fel_dspy/              # DSPy-based FEL training
tests/                     # pytest with pytest-asyncio
examples/                  # Reference implementations
fastapi/                   # Production REST API (entry point: main.py)
├── routes/                # Route modules (kbase, fel0/1/2, layers, routes, embeddings, dialog, feedback)
├── main.py                # App setup, lifespan (AsyncExitStack), middleware, routers
```

### Core Components

**Agent Framework:**

- `Agent` - Stateless LLM agent (app-scoped)
- `UAgent` - Unified async agent (local functions + MCP tools). Async-only: use `await agent(dialog)`. Async context manager for MCP lifecycle.
- `Dialog` / `Scratchpad` - Session-scoped state (unified for sync/async). `Dialog` has `last_message` property. Subclasses: `DialogInMemory`, `DialogSlidingWindow`. `DialogManager`/`DialogManagerInMemory` for multi-session management.
- `Observer` / `ObserverBase` - Unified observability across components

**Flow-Based Programming:**

- `Flow` / `Node` - Workflow execution. `Flow.__call__()` (sync) and `Flow.acall()` (async). Both license-gated.
- `PNode`, `CNode` - Parallel and concurrent patterns (inherit from `NodeNoop`). `CNode` stores results in `scratchpad[CNode.RESULTS]`, returns `SUCCESS`/`FAILURE`/`EXCEPTION`.
- `FlowRepr` / `NodeRepr` / `EdgeRepr` - Serializable graph representation (Pydantic models). `FlowRepr` describes a complete flow topology (nodes, edges, params, start node) as JSON. `FlowRepr.dump(path)` / `FlowRepr.load(path)` persist/restore via fsspec. `FlowRepr.to_node()` reconstructs the live node graph. `NodeRepr` resolves classes by dotted path or namespace lookup, with optional wheel injection.
- Linking: `>>` (sequential), `- "action" >>` (conditional), self-reference (loops)

**FEL System (Find Existing Location):**

- `FEL0/1/2` - Three-layer abstraction for spatial/semantic search. Always use consistent levels within workflows; don't mix.
- `FELTextMeta` - Persistence for `List[TextMeta]` as `data.json` under `{kb_path}/{fel_dir}/`. Supports `dump(kb_path)`/`load(kb_path, fel_dir)`/`load_cache(...)`/`+=`.
- `FELNode` (`FELNode0`, `FELNode1`, `FELNode2`) - Unified Flow Node wrappers for FEL extraction (LLM-based via `Skill` system) in `fel/fel_node.py`.
- `FELFlow` - Top-level orchestrator wiring `ReplacePrompt >> FELNode0 -> (FELNode1 or FELNode2)`.
- `VSSNumpy` - Vector store backend (numpy-based). `dump(kb_path, vss_dir)`/`load(kb_path, vss_dir)` persist `data.npz`. Supports `+=` to append embeddings.

**Knowledge Base:**
- `KBase` - Unified container for all KB components (Layers, FEL data, Routes, graphs, skills, feedback). Instance methods `load()`/`dump()` with fsspec for cloud storage. Class method `KBase.from_path(base_path)` for convenience. `vars(kbase)` returns raw attribute references.
- `FELData` - Dataclass pairing `text_meta` (List[TextMeta]) with their `embeddings` (numpy array) for a single FEL level.
- KB folder layout: `Layers.json`, `FEL0/`, `FEL1/`, `FEL2/` (each with `data.json`, `data.npz`, `meta.json`), `Routes.json`, `graphs/`, `skills/`, `feedback/`

**Encoder:**

- `Encoder` (abstract) with `from_name("provider:model")` factory and `instance()` cached singleton
- `EncoderLocal` (SentenceTransformer), `EncoderLitellm` (LiteLLM API), `EncoderFastembed` (FastEmbed)
- Distinguishes `encode_document()` vs `encode_query()` for asymmetric embedding models

**Other Core:**

- `SemanticRouter` - Intent classification and routing
- `Skill` - SKILL.md parser with YAML frontmatter and mustache rendering (`render`/`render2`). Both render methods automatically inject a `datetime` context variable (UTC date and time) into the mustache template — SKILL.md files should include `{{{datetime}}}` to render it; callers should **not** build datetime strings manually. Uses LRU caching; clear with `Skill.load.cache_clear()` when developing. Loads by name from `GAIT_SKILLS_PATH` or `GAIT_HOME/skills`.
- `MCPServer` / `MCPAgent` - MCP protocol integration (requires lifecycle: `connect()`, `call_tool()`, `disconnect()`)
- `Feedback` / `FeedbackManager` - User feedback collection with pluggable backends (`FeedbackCSV`, `FeedbackJSON`, `FeedbackSQL`)
- `TaskManager` / `TaskManagerInMemory` - Background task tracking with async API. `TaskManager.instance()` returns default in-memory implementation. Async context manager for lifecycle. Models: `TaskInfo`, `TaskStatus`.

### Stateful vs Stateless (Critical Architectural Principle)

**Stateless (app-scoped):** `Agent`, `Flow` nodes, tools - created once, reused across sessions
**Stateful (session-scoped):** `Dialog`, `Scratchpad` - per-session, short-lived

Maintain this distinction strictly when designing new components.

## Key Patterns

### Lazy Imports

- All public APIs register in `_LAZY_IMPORTS` dict (~lines 390-590 in `src/gait/__init__.py`)
- Import as `from gait import ComponentName` - triggers lazy load on first access
- **Never** do direct internal imports like `from gait.fel.x import Y`
- New public APIs must be registered in `_LAZY_IMPORTS`

### Tool Integration

**Function-based:** Must use Sphinx docstrings with `:param`, `:return:` — LLM won't see improperly formatted docstrings.

```python
def calculate_percentage(value: float, percentage: float) -> float:
    """Calculate what percentage of a value is.
    :param value: The value to calculate the percentage of.
    :return: The percentage value.
    """
    return value * percentage / 100.0
```

**Pydantic BaseModel:** Field descriptions + `__call__` implementation. Pass class, not instance.

```python
class GetLatLon(BaseModel):
    """Get latitude and longitude of a location."""
    location: str = Field(..., description="City, state, zipcode, or country")
    def __call__(self, *args, **kwargs): ...

agent = Agent(model="azure/gpt-4.1", functions=[GetLatLon])
```

**Scratchpad access:** Include `__SCRATCHPAD__` parameter name to access session storage.

### Flow Node Linking

```python
(start := ProcessNode()) >> EndNode()           # Sequential
router = RouterNode()
router - "path_a" >> NodeA()                     # Conditional
loop = LoopNode()
loop - "continue" >> loop                        # Loop
loop - Node.DEFAULT >> EndNode()
```

### Observers

Extend `ObserverBase`, implement `_emit()`, set `category_len` (default 10). Don't override `__call__` or `acall`.

```python
class CustomObserver(ObserverBase):
    category_len = 12
    def _emit(self, formatted_message: str, is_exception: bool = False, **kwargs):
        send_to_system(formatted_message)
```

### FastAPI Route Patterns

**Async I/O via executor:** All file dump operations in route handlers must use `run_in_executor` to avoid blocking the event loop. Use explicit parameters (not closures) for thread safety:

```python
async def put_endpoint(request: Request, kb_entry: KBEntry = Depends(get_kb_entry)):
    kb_entry.kbase.property = new_value  # Set property first

    def _save(obj, kb_path):             # Explicit params, no closures
        obj.dump(kb_path)

    loop = asyncio.get_running_loop()
    await loop.run_in_executor(request.app.state.executor, _save, obj, kb_entry.kb_path)
```

**Background tasks with CPU-bound work:** Use `asyncio.to_thread()` inside async background tasks to offload CPU-bound operations (e.g., `encoder.encode_document()`) off the event loop.

**App state (lifespan):** Managed resources use `AsyncExitStack` in `main.py` lifespan: `feedback_manager`, `task_manager`, `executor`. Access via `request.app.state.<name>`.

### Message Utilities

Use from `utils.py`: `s_message()`, `u_message()`, `a_message()`, `t_message()`, `i_message()`

## Adding New Features

1. **Tools:** Follow Sphinx docstring (functions) or Pydantic BaseModel pattern
2. **Observers:** Extend `ObserverBase`, implement `_emit()`
3. **FEL components:** Use FEL0/1/2 three-layer abstraction consistently
4. **Flow nodes:** Extend `Node`, implement action-based routing with `>>`
5. **MCP tools:** Implement `MCPServer` abstract interface
6. **Skills:** Create SKILL.md files with YAML frontmatter and mustache templates. Include `{{{datetime}}}` in the body for automatic UTC date/time injection via `render`/`render2`
7. **Register new public APIs** in `_LAZY_IMPORTS`

## Environment & License

**License Requirement:** Agent and Flow require a license. Set `GAIT_LICENSE_PATH` or `GAIT_LICENSE_DATA` env var.

**LLM Configuration:** Uses LiteLLM. Key env vars: `AZURE_API_URL`, `AZURE_API_BASE`, `AZURE_API_KEY`, `AZURE_API_VERSION`, `LLM_MODEL_NAME`, `EMB_MODEL_NAME`. See README.md for full list.

**Cloud Storage (fsspec):** `get_filesystem()` auto-detects protocol from path prefix:

- S3: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` (optional: `AWS_REGION`, `AWS_ENDPOINT_URL`, `AWS_SESSION_TOKEN`)
- GCS: `GOOGLE_APPLICATION_CREDENTIALS`
- Azure: `AZURE_CONN_STR`
- Install extras: `.[s3fs]`, `.[gcsfs]`, `.[adlfs]`, or `.[felfs]` for all three

**Token Management:** `TOKEN_API_URL`, `TOKEN_API_KEY`, `TOKEN_API_MINUTES` for `TokenManagerURL`. `AZURE_AD_TOKEN_PATH` for Azure AD token augmentation.

**Skills:** `GAIT_SKILLS_PATH` or `GAIT_HOME/skills` for skill file lookup by name.

**FastAPI config:** `fastapi/.env_sample` and `fastapi/settings_sample.json` for REST API configuration.

## Debugging Checklist

- License path/data set? (`GAIT_LICENSE_PATH` / `GAIT_LICENSE_DATA`)
- Tool docstrings Sphinx-format? (`:param`, `:return:`)
- Async tests marked with `@pytest.mark.asyncio`? `conftest.py` registers pytest-asyncio plugin.
- Complex flows? Use `flow_to_mermaid(flow)` to visualize topology.
- Vision models auto-detect device (mps → cuda → cpu); pass explicit `device` for reproducible tests.

## Build System

- Build backend: `hatchling` (configured in `pyproject.toml`)
- Version sourced from `src/gait/__version__.py` via `tool.hatch.version.path`
- Python requires: 3.10 - 3.13.7

## Docker

```bash
# FastAPI container
docker build -t gait-fastapi -f fastapi/Dockerfile .
docker run -it --rm -p 8000:8000 -v ${HOME}/data:/data gait-fastapi

# PostgreSQL & Redis for backend integration testing
docker compose up    # Start
docker compose down  # Stop
```
