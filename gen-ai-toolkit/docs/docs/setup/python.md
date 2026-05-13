---
icon: simple/python
---

# Using GAIT with Python
GAIT can be used as a standalone python package with Jupyter lab. This is best for building and testing AI agents interactively in a Jupyter notebook environment.

If you haven't already - install GAIT with the installation [guide](../installation.md). 

## Jupyter Lab Setup
To use the Jupyter lab interface and notebooks, you need to install the `jupyterlab` package. You can do this by running the following command within your gait installation environment:

### 1. **Install Jupyter:**
```bash
# Windows
pip install ".[jupyter]"

# macOS/Linux
uv pip install ".[jupyter]"
```

### 2. **Launch Jupyter Lab:**
```bash
jupyter lab --no-browser --port 8889
```

### 3. **Explore example notebooks:**

Confirm everything is working by running a notebook from the [sample notebooks](../notebooks/index.md)