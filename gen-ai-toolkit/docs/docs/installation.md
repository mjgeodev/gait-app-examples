---
icon: material/download
---

# Installing the Generative AI Toolkit
The **Generative AI Toolkit (GAIT)** is supported on **Windows**, **macOS**, and **Linux** and can be used in multiple ways:

- As a local Python package (with Jupyter support)
- As an ArcGIS Pro toolbox
- As a web-based tool using FastAPI

This guide walks you through the complete installation process to get the toolkit running in your environment. After installing, go to [Setup](setup/index.md) to configure your preferred application.

---
## Environment Variables

This project uses [LiteLLM](https://docs.litellm.ai/docs/providers) to connect with LLMs.

### GAIT_Home 
Set the `GAIT_HOME` environment variable where to your toolkit directory is installed. For example:

Windows
```bash
setx GAIT_HOME "%HOMEPATH%\gen-ai-toolkit" /M 
```

Mac/Linux
```bash
export GAIT_HOME="$HOME/gen-ai-toolkit"
```

### Azure OpenAI Full Example

```bash
AZURE_API_URL=https://ist-apim-aoai.azure-api.net/load-balancing
AZURE_API_BASE=https://ist-apim-aoai.azure-api.net/load-balancing/gpt-4.1
AZURE_API_DEPLOYMENT=gpt-4.1
AZURE_API_KEY=<your-api-key-here>
AZURE_API_VERSION=2024-10-21
KMP_DUPLICATE_LIB_OK=TRUE
LLM_MODEL_NAME=azure/gpt-4.1
EMB_MODEL_NAME=multi-qa-mpnet-base-cos-v1
GAIT_HOME=%HOMEPATH%\gen-ai-toolkit
```

<!-- | `GIS_CREDENTIALS_PATH` | Path to GIS credentials JSON file | `/path/to/gis_credentials.json` | Create Sample Credentials File | -->

**Windows (setx):**
```bash
setx AZURE_API_URL "https://ist-apim-aoai.azure-api.net/load-balancing" /M
setx AZURE_API_BASE "https://ist-apim-aoai.azure-api.net/load-balancing/gpt-4.1" /M
setx AZURE_API_DEPLOYMENT "gpt-4.1" /M
setx AZURE_API_KEY "<your-api-key-here>" /M
setx AZURE_API_VERSION "2024-10-21" /M
setx KMP_DUPLICATE_LIB_OK "TRUE" /M
setx LLM_MODEL_NAME "azure/gpt-4.1" /M
setx EMB_MODEL_NAME "multi-qa-mpnet-base-cos-v1" /M
setx GAIT_HOME "%HOMEPATH%\gen-ai-toolkit" /M 
```
:material-alert: **Note**: The above values are placeholders and should be replaced with your own values and are very specific to the ESRI Azure OpenAI API.

### AWS Bedrock Full Example
```bash
AWS_BEARER_TOKEN_BEDROCK="your-own-api-key-here"
KMP_DUPLICATE_LIB_OK=TRUE
LLM_MODEL_NAME="bedrock/us.meta.llama3-2-90b-instruct-v1:0"
EMB_MODEL_NAME=multi-qa-mpnet-base-cos-v1
GAIT_HOME=%HOMEPATH%\gen-ai-toolkit
```
To fetch the model name, go to the "Infer" tab in the AWS Bedrock console on the left and select "Cross-region inference". Then select desired model.
To fetch api key, go to the "Discover" tab on the left and select "API keys". Then generate short term or long term api key.

:material-alert: **Note**: The above values are placeholders and should be replaced with your own values.

### Other LLM Providers
For OpenAI, Claude, Anthropic, or other providers, refer to [LiteLLM documentation](https://docs.litellm.ai/docs/providers) for the appropriate environment variables.
---

## Windows with ArcGIS Pro 3.5 Installation
For ArcGIS Pro 3.5+ users, use the dedicated installer scripts. 

:material-alert: **Note**: When changing env variables its recommended to fully restart ArcGIS Pro.

### 1. **Create conda environment**
Open python command prompt. This can be found under Windows start menu programs under the ArcGIS folder or do a search for `Python Command Prompt`
![Python Command Prompt](images/pycmd.png){ width="400" }

Run the following within python command prompt: 
```terminal
conda create --name gen-ai-toolkit --clone arcgispro-py3
proswap gen-ai-toolkit
```

### **2. Clone or extract the toolkit**

From source:

```terminal
cd %HOMEPATH%
git clone https://github.com/EsriPS/gen-ai-toolkit
cd gen-ai-toolkit
```

Or extract from zip file to your home directory.

### **3. Run installer script**

For Pro 3.5:

```terminal
install-arcgis-35.bat
```

For Pro 3.6:

```terminal
install-arcgis-36.bat
```

### **4. Verify installation**
The 00_diagnose_import file will confirm your installation is setup properly. Run it with:
```terminal
python examples/00_diagnose_import.py
```
You can also run:
```
python -c "import gait;print(gait.__version__)"
```

GAIT is now installed - go to [Setup](setup/index.md) to configure your preferred application.

---

## MacOS/Linux Installation
### **1. Prerequisites**
If on Linux update with `sudo apt update` and install gcc with `sudo apt install gcc`

Install the latest version of [uv](https://docs.astral.sh/uv/getting-started/installation/)

### **2. Clone or extract the toolkit**

From source:

```terminal
cd %HOMEPATH%
git clone https://github.com/EsriPS/gen-ai-toolkit
cd gen-ai-toolkit
```

Or extract from zip file to your home directory.

### **3. Setup env**

```bash
uv venv --python=python3.11 --seed
source .venv/bin/activate
uv pip install -U ".[mac-linux]"
```
:material-alert: **Note:** You can update uv using `uv self update`.

### **4. Verify installation**
The 00_diagnose_import file will confirm your installation is setup properly. Run it with:
```terminal
python examples/00_diagnose_import.py
```
You can also run:
```
python -c "import gait;print(gait.__version__)"
```
GAIT is now installed - go to [Setup](setup/index.md) to configure your preferred application.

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
Accelerate AI processing with GPU support for faster inference and embedding generation.

### Windows with ArcGIS Pro 3.5

```bash
conda create -n dl arcpy=3.5 deep-learning-essentials
proswap dl
python -c "import torch; print(torch.cuda.is_available())"
```

### Linux

Install PyTorch with CUDA 12.8 support:

```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
```

For other platforms and CUDA versions, see the [PyTorch installation guide](https://pytorch.org/get-started/locally/).

### Verify GPU Access

```python
import torch
print(f"CUDA available: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"Device: {torch.cuda.get_device_name(0)}")
```

The toolkit automatically detects and uses available GPU acceleration (CUDA for NVIDIA, MPS for Apple Silicon).