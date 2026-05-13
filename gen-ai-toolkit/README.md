# Generative AI Toolkit (G.AI.T)

<img src="media/GAIT2.png" width="256px" alt="G.AI.T Logo"/>

## Overview

## GAIT License (Internal Only)

As of GAIT version 0.8.45, a license is now required to access core functionality, specifically the Agent and Flow modules.

A license for internal use can be downloaded from this location: [GenAI Toolkit - Esri](https://esriis-my.sharepoint.com/:f:/g/personal/mich4255_esri_com/EowSH7ig8yFNvX58eA2_joUBqxQ7SPosGBPjFyAUFz8oMg?e=zi0Ir3)

Download the license and place it in a secure location. Set the following SYSTEM environment variable to point to the license:

```terminal
GAIT_LICENSE_PATH=/path/to/your/license
```
Note that the above values are placeholders and should be replaced with your own values and are very specific to the ESRI Azure OpenAI API.

With this, GAIT will be fully authorized.

### Authorize Via License Data (alternate method)

Instead of using the GAIT_LICENSE_PATH variable to point to a license file, the license information can be assigned to a
SYSTEM environment variable directly. To do this, set the following SYSTEM environment variable, using ":" to separate the license values:

```terminal
GAIT_LICENSE_DATA=your_user:your_date:your_signature:your_public_key
```

Note that the above values are placeholders and should be replaced with your own values. For the signatures, remove any buffer characters
such as `-----END PUBLIC KEY-----` before placing the value in your SYSTEM environment variable.

Once this variable is set, GAIT will be fully authorized.

G.AI.T is a comprehensive Python framework for building intelligent, production-ready LLM applications with a focus on agent systems, multi-agent orchestration, semantic routing, and spatial query processing. It provides high-level abstractions for:

- **Agent Framework**: Stateless agents with tool integration and multi-agent orchestration via `Agency`
- **Flow-Based Programming**: Declarative workflows with conditional routing, parallel processing, and loops
- **FEL System**: Find Existing Location queries combining semantic search with LLM reasoning across spatial data
- **Database Integrations**: SQL query generation and execution across DuckDB, PostGIS, Spark, and Databricks

Designed for seamless integration with ArcGIS Pro and deployable as a REST API via FastAPI.

**📚 [G.AI.T Documentation](https://esrips.github.io/gen-ai-toolkit/)**

---

## Installation

Choose your installation path based on your use case:

### ArcGIS Pro (Windows)

For ArcGIS Pro 3.5+ users, use the dedicated installer scripts:

**1. Create conda environment**

```terminal
conda create --name gen-ai-toolkit --clone arcgispro-py3
proswap gen-ai-toolkit
```

**2. Clone or extract the toolkit**

From source:

```terminal
cd %HOMEPATH%
git clone https://github.com/EsriPS/gen-ai-toolkit
cd gen-ai-toolkit
```

Or extract from zip file to your home directory.

**3. Run installer script**

For Pro 3.5:

```terminal
install-arcgis-35.bat
```

For Pro 3.6:

```terminal
install-arcgis-36.bat
```

**4. Verify installation**

```terminal
python examples\00_diagnose_import.py
```

**5. Configure ArcGIS Pro integration**

Set the `GAIT_HOME` environment variable to your toolkit directory:

```terminal
setx GAIT_HOME "%HOMEPATH%\gen-ai-toolkit" /M
```

Then start ArcGIS Pro and add `GAITAdmin.pyt` from the `toolboxes` folder. See [GAITAdmin documentation](toolboxes/GAITAdmin.md) for details.

### MacOS / Linux

**Prerequisites:**

- Python 3.11+ (3.13 recommended)
- [uv](https://docs.astral.sh/uv/getting-started/installation/) package manager
- `git`

**Installation:**

```terminal
git clone https://github.com/EsriPS/gen-ai-toolkit
cd gen-ai-toolkit
rm -rf .venv
uv venv --python=python3.13 --seed
source .venv/bin/activate
uv pip install -U ".[mac-linux]"
```

**Ubuntu setup:**

```terminal
sudo apt update
sudo apt install gcc git
```

**Verify installation:**

```terminal
python -c "import gait; print(gait.__version__)"
```

---

## Configuration

G.AI.T uses [LiteLLM](https://docs.litellm.ai/docs/providers) to interact with various LLM providers. Configure your LLM provider via environment variables.

### Esri Azure OpenAI (IST deployment)

If you have access to the Esri Azure OpenAI endpoint, set these system environment variables:

```terminal
AZURE_API_URL=https://ist-apim-aoai.azure-api.net/load-balancing
AZURE_API_BASE=https://ist-apim-aoai.azure-api.net/load-balancing/gpt-4.1
AZURE_API_DEPLOYMENT=gpt-4.1
AZURE_API_KEY=<your-api-key-from-IST>
AZURE_API_VERSION=2024-10-21
KMP_DUPLICATE_LIB_OK=TRUE
LLM_MODEL_NAME=azure/gpt-4.1
EMB_MODEL_NAME=multi-qa-mpnet-base-cos-v1
```

**Windows (setx):**

```terminal
setx AZURE_API_URL "https://ist-apim-aoai.azure-api.net/load-balancing" /M
setx AZURE_API_BASE "https://ist-apim-aoai.azure-api.net/load-balancing/gpt-4.1" /M
setx AZURE_API_DEPLOYMENT "gpt-4.1" /M
setx AZURE_API_KEY "<your-api-key-from-IST>" /M
setx AZURE_API_VERSION "2024-10-21" /M
setx KMP_DUPLICATE_LIB_OK "TRUE" /M
setx LLM_MODEL_NAME "azure/gpt-4.1" /M
setx EMB_MODEL_NAME "multi-qa-mpnet-base-cos-v1" /M
```

### Other LLM Providers

For OpenAI, Claude, Anthropic, or other providers, refer to [LiteLLM documentation](https://docs.litellm.ai/docs/providers) for the appropriate environment variables and model naming conventions.

---

## Usage

### Jupyter Lab

To explore the toolkit interactively:

```terminal
uv pip install ".[jupyter]"
jupyter lab --IdentityProvider.token="" --allow-root --no-browser --port 8989
```

Access at `http://localhost:8989`. See `notebooks/` directory for examples.

**Security note:** The above command has no authentication. Use a token in production.

### FastAPI Server

To deploy G.AI.T as a REST API:

```terminal
uv pip install ".[fastapi]"
cd fastapi
fastapi dev main.py --app app
```

Access API documentation at `http://localhost:8000/docs`.

For production deployment and detailed configuration, see [fastapi/README.md](fastapi/README.md).

### Python Library

Use G.AI.T directly in your applications:

```python
from gait import Agent

agent = Agent(
    model="azure/gpt-4.1",
    functions=[your_tools_here]
)

response = agent.invoke("Your prompt here")
```

See the `examples/` directory and [G.AI.T documentation](https://esrips.github.io/gen-ai-toolkit/) for detailed API usage.

---

## Optional Dependencies

Install additional features as needed:

```terminal
# Vector store support (choose one)
uv pip install ".[faiss]"    # Facebook AI Similarity Search
uv pip install ".[chroma]"   # Chroma vector database

# Cloud storage (choose one)
uv pip install ".[s3fs]"     # AWS S3
uv pip install ".[adlfs]"    # Azure Data Lake
uv pip install ".[gcsfs]"    # Google Cloud Storage

# DSPy for FEL training
uv pip install ".[dspy]"

# Development and testing
uv pip install ".[dev]"
```

---

## GPU Acceleration (Optional)

GPU acceleration is recommended for embedding models and large-scale inference.

### Windows with ArcGIS Pro 3.5

Create a dedicated conda environment with deep learning essentials:

```terminal
conda create -n dl arcpy=3.5 deep-learning-essentials
proswap dl
python -c "import torch; print(torch.cuda.is_available())"
```

### Linux / MacOS

Follow [PyTorch's installation guide](https://pytorch.org/get-started/locally/) for your OS and CUDA version. Example for CUDA 12.8:

```terminal
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
```

---

## Building and Distribution

### Build wheel package

```terminal
python -m build
```

This produces a pure-Python wheel (`py3-none-any`) and an sdist tarball in `dist/`.
Use `python -m build --wheel` to build only the wheel.

### Build platform-specific binary wheel (Nuitka)

Binary wheels compile `src/gait` into native `.so` (Linux/macOS) or `.pyd` (Windows) using Nuitka,
then package the compiled artifact into a platform-tagged wheel. This replaces the manual Nuitka
workflow for wheel-based distribution.

**Prerequisites:**

```terminal
uv pip install nuitka ordered-set hatchling build
```

**Build for the current platform:**

```terminal
GAIT_BUILD_BINARY=1 python -m build --wheel --no-isolation
```

Or use the convenience script:

```terminal
./build_wheels.sh          # binary wheel for current platform
./build_wheels.sh --pure   # pure-Python wheel (no Nuitka)
```

The resulting wheel is platform-tagged (the `cp3XY` portion matches the Python
version used to build, e.g. `cp311`, `cp313`):

| Platform | Wheel filename |
|---|---|
| Linux x86_64 | `gen_ai_toolkit-{ver}-cp3XY-cp3XY-manylinux_2_28_x86_64.whl` |
| macOS arm64 | `gen_ai_toolkit-{ver}-cp3XY-cp3XY-macosx_11_0_arm64.whl` |
| Windows amd64 | `gen_ai_toolkit-{ver}-cp3XY-cp3XY-win_amd64.whl` |

To build for all three platforms, run the build once on each (or use CI matrix jobs).
For Linux, a manylinux container works:

```terminal
docker run --rm -v "$PWD":/io -w /io \
  quay.io/pypa/manylinux_2_28_x86_64 \
  bash -c "pip install nuitka ordered-set hatchling build && \
    GAIT_BUILD_BINARY=1 GAIT_MANYLINUX=manylinux_2_28 python -m build --wheel --no-isolation"
```

The Docker build (`fastapi/Dockerfile`) automatically prefers a platform-specific Linux binary wheel
from `dist/` and falls back to the pure-Python wheel when no binary is available.  Set
`GAIT_MANYLINUX=manylinux_2_28` during the build (as shown above) to produce a wheel with a
`manylinux` tag; without it the wheel carries a plain `linux_*` tag.

### Package for distribution (`gait-package`)

The `gait-package` CLI builds a binary wheel, copies examples/notebooks/fastapi files,
generates a `requirements.txt`, and produces a distributable `.zip` in `dist/{OS}/`.

```bash
# Install build prerequisites
pip install nuitka ordered-set hatchling build

# Run from the repo root
gait-package -O macOS -P 3.6
gait-package -O windows -P 3.5 -E "duckdb,postgres"
gait-package                    # auto-detects OS, no ArcGIS pins
```

- `-O` / `--os`: `windows`, `macOS`, or `linux` (auto-detected if omitted)
- `-P` / `--pro-version`: `3.5` or `3.6` (omit for non-ArcGIS builds)
- `-E` / `--extras`: comma-separated additional `pyproject.toml` extras

See [package/readme.md](package/readme.md) for full details.

### Compile to binary (Nuitka) — standalone

For distribution as compiled Python extensions outside of a wheel:

```terminal
uv pip install -U nuitka
python -m nuitka --remove-output --mode=package src/gait
```

This produces `.so` files (Linux) or `.pyd` files (Windows). Package these along with `gait.pyi` for distribution.

On MacOS, Install:

```terminal
brew install gcc
```

On Windows, Install:

- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- [Visual Studio 2022 Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/)

After installation:

```terminal
nuitka --version
```

Should show MSVC 14.3 availability.


---

## Development

### Run tests

```terminal
pytest tests/
```

### Check your installation

```terminal
python examples/00_diagnose_import.py
```

### Build documentation

Updates to the docsite should be made in the /docs folder

---

### Docker Compose
In the repo root, you will find a YAML configuration for Docker Compose. This is useful for testing backend integrations with PostgreSQL & Redis. With Docker running your system, execute the following commands:

```bash
# Start it up
docker compose up

# Take it down
docker compose down
```

## Documentation Structure

- **This README**: Installation, configuration, and quick-start guide
- **[G.AI.T Docs](https://esrips.github.io/gen-ai-toolkit/)**: API reference, tutorials, and architecture
- **[CLAUDE.md](./CLAUDE.md)**: Guidance for Claude Code when working in this repository
- **[REFERENCES.md](./REFERENCES.md)**: Academic papers, resources, and citations
- **[fastapi/README.md](fastapi/README.md)**: REST API deployment and configuration
- **[toolboxes/GAITAdmin.md](toolboxes/GAITAdmin.md)**: ArcGIS Pro toolbox documentation

---

## License

See LICENSE file for details.

## Security Scanning

The following Security scanning tools are run against the repository on a weekly basis:

- Snyk Code (SAST / static analysis of source):
  - Static analysis of application source code to find security issues (coding vulnerabilities, insecure patterns, some CWE/CVE-style findings).
  - Results can be viewed in the [security tab](https://github.com/EsriPS/gen-ai-toolkit/security) of this repo
- Snyk Open Source (SCA / dependency scanning & monitoring):
  - Detect known vulnerabilities in dependencies (CVE-style findings) and report on the health of dependencies (e.g. maintenance, release frequency, etc.)
  - Results can be viewed in the Snyk Project dashboard, access must be requested internally via ServiceNow
