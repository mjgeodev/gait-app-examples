# Generative AI Toolkit Installation Instructions

## Prerequisites

Before starting, ensure you have the following items from your team:

- **GAIT Package**: Contains a platform-specific wheel (.whl), example scripts, requirements.txt, and directories (examples/, notebooks/, fastapi/, graphs/, skills/)
- **License File**: A .lic file for the Generative AI Toolkit

## Initial Setup

1. Create a root directory named `gait` for this installation
2. Place both the GAIT package and license file into the `gait` directory
3. Extract the GAIT package .zip file
4. Move all contents from the extracted folder directly into the `gait` folder
5. Clean up: Delete the .zip file and any empty directories from extraction

## Environment Variables

The GAIT toolkit uses [LiteLLM](https://docs.litellm.ai/docs/providers) for interfacing with multiple LLM providers. Configure the appropriate variables for your environment.

### Azure OpenAI (Esri)

If using the Esri Azure OpenAI endpoint, set these **system environment variables**:

```bash
AZURE_API_URL=https://ist-apim-aoai.azure-api.net/load-balancing
AZURE_API_BASE=https://ist-apim-aoai.azure-api.net/load-balancing/gpt-4.1
AZURE_API_DEPLOYMENT=gpt-4.1
AZURE_API_KEY=your-own-api-key-here-provided-by-IST
AZURE_API_VERSION=2024-10-21
KMP_DUPLICATE_LIB_OK=TRUE
```

> ⚠️ Replace placeholder values with your actual credentials. These values are specific to the Esri Azure OpenAI API.

**Recommended optional variables:**

```bash
LLM_MODEL_NAME=azure/gpt-4.1
EMB_MODEL_NAME=multi-qa-mpnet-base-cos-v1
```

#### Windows Setup

Open **Command Prompt as Administrator** and run:

```cmd
setx AZURE_API_URL "https://ist-apim-aoai.azure-api.net/load-balancing" /M
setx AZURE_API_BASE "https://ist-apim-aoai.azure-api.net/load-balancing/gpt-4.1" /M
setx AZURE_API_DEPLOYMENT "gpt-4.1" /M
setx AZURE_API_KEY "your-own-api-key-here" /M
setx AZURE_API_VERSION "2024-10-21" /M
setx KMP_DUPLICATE_LIB_OK "TRUE" /M
setx LLM_MODEL_NAME "azure/gpt-4.1" /M
setx EMB_MODEL_NAME "multi-qa-mpnet-base-cos-v1" /M
```

> ⚠️ Close and reopen Command Prompt after setting variables to ensure they take effect.

### GAIT License Configuration

Set these **system environment variables** based on your installation paths.

```bash
GAIT_HOME=/path/to/gait
GAIT_LICENSE_PATH=/path/to/your/license.lic
```

> ⚠️ Replace the paths with your actual installation and license file locations.
> `PYTHONPATH` is no longer needed — the wheel installs gait into the environment's site-packages.

#### Windows Setup

Open **Command Prompt as Administrator** and run:

```cmd
setx GAIT_HOME "C:\path\to\gait" /M
setx GAIT_LICENSE_PATH "C:\path\to\your\license.lic" /M
```

> ⚠️ Close and reopen Command Prompt after setting variables to ensure they take effect.

## Virtual Environment Setup

### Windows with ArcGIS Pro 3.5/3.6

#### Important Migration Note

> ⚠️ **If upgrading**: In previous versions, the binary file was copied into the ArcGIS Pro Conda environment's site-packages. You **MUST** remove it from that location before proceeding.

#### Setup Steps

1. Open **ArcGIS Python Command Prompt** from `Start > ArcGIS > Python Command Prompt`

2. Create a new conda environment by cloning the base ArcGIS environment:
   ```cmd
   conda create --name gen-ai-toolkit --clone arcgispro-py3
   ```

3. Activate the new environment:
   ```cmd
   proswap gen-ai-toolkit
   ```

4. Navigate to your GAIT installation directory:
   ```cmd
   cd C:\path\to\gait
   ```
   > ⚠️ Replace path with your actual GAIT directory

5. Install the GAIT wheel (this also installs dependencies):
   ```powershell
   pip install (Get-Item wheel\gen_ai_toolkit-*.whl)
   ```
   Or install the wheel with the requirements file for additional dependencies:
   ```powershell
   pip install (Get-Item wheel\gen_ai_toolkit-*.whl) -r requirements.txt
   ```
   > ⚠️ These commands use PowerShell. If using Command Prompt, replace the glob
   > with the exact wheel filename, e.g. `pip install wheel\gen_ai_toolkit-0.10.11-cp313-cp313-win_amd64.whl`

6. Verify the installation:
   ```cmd
   python -c "import gait;print(gait.__version__)"
   ```

#### Verification and Testing

Run the diagnostic script to verify the import:

```cmd
python examples\00_diagnose_import.py
```

**For Azure/OpenAI users:** Run the basic example to confirm API connectivity:

```cmd
python examples\01_bare_minimum.py
```

Expected output: Answer to "What is the meaning of the number 42?"

**For Ollama users:** If you have [Ollama](https://ollama.com/) installed with the `ministral-3:latest` model:

```cmd
python examples\01_bare_minimum_ollama.py
```

**Additional examples:** Continue exploring other example scripts with the same pattern, substituting the script name as needed.

### macOS/Linux

#### Prerequisites

Verify the `wheel/` directory (containing `gen_ai_toolkit-*.whl`) and `requirements.txt` are in your GAIT directory, then navigate to it:

```bash
cd /path/to/gait
```

#### Setup Steps


1. Install the `uv` package manager if not already installed:
   ```bash
   pip install uv
   ```
   > You can update it later with: `uv self update`

2. Create a virtual environment with Python 3.11:
   ```bash
   uv venv --python=python3.11 --seed
   ```

3. Activate the environment:
   ```bash
   source .venv/bin/activate
   ```

4. Install the GAIT wheel (this also installs dependencies):
   ```bash
   uv pip install wheel/gen_ai_toolkit-*.whl
   ```
   Or install the wheel with the requirements file for additional dependencies:
   ```bash
   uv pip install wheel/gen_ai_toolkit-*.whl -r requirements.txt
   ```

5. Verify the installation:
   ```bash
   python -c "import gait;print(gait.__version__)"
   ```
#### Verification and Testing

Run the diagnostic script to verify the import:

```cmd
python examples/00_diagnose_import.py
```

**For Azure/OpenAI users:** Run the basic example to confirm API connectivity:

```cmd
python examples\01_bare_minimum.py
```

Expected output: Answer to "What is the meaning of the number 42?"

**For Ollama users:** If you have [Ollama](https://ollama.com/) installed with the `ministral-3:latest` model:

```cmd
python examples\01_bare_minimum_ollama.py
```

**Additional examples:** Continue exploring other example scripts with the same pattern, substituting the script name as needed.