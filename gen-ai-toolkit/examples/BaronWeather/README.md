# Baron Weather Flow 
This code is an example template package for creating your own flow Node plugin. The idea is that the GAIT FastAPI can be setup to dynamically import node plugins with importlib at runtime. 

## Installation: 
- Copy the specific template from GAIT/flow_templates to a new folder
- cd to the copied folder
- Then do `uv venv --python=python3.11 --seed`
- `source .venv/bin/activate`
- Make sure `$GAIT_HOME` env var is set to where your GAIT installation is and then run `install-gait.sh` which installs the latest python wheel from gait. 
- Create .env that follows .env_sample. ACCESS_KEY and ACCESS_KEY_SECRET are from the Baron API. 
- Run with `python main.py` which should start the flow and print the weather conditions. 

## Editing the template plugin for your workflow:
- Edit gaitbaron.py to add your custom flow node and agent. 
- Update pyproject.toml dependencies with your packages 
- Verify the flow is working by updating the nodes imports in main.py and then run `python main.py`
- Install the python package into your environment with `uv pip install -U .`
- Build the template wheel with `python -m hatchling build`
- Verify the whl imports successfully by creating an external python env and pip install the whl