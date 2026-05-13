# Gen AI Toolkit in FastAPI

This is a sample example of how to use Gen AI Toolkit in a FastAPI application.

## Installation - ArcGIS Pro

Activate `gen-ai-toolkit` conda environment created earlier in the root README.md file, then execute the following commands using ArcGIS Pro Python Command Prompt:

- `prowap gen-ai-toolkit`
- `pip install -U ".[arcgis35,fastapi]"`

## Installation - MacOS or Linux

- `uv pip install -U ".[fastapi]"`

## Setup

- Create a `.env` file that follows the sample `.env_sample`.
- Create a `settings.json` that follows the sample `settings_sample.json`.

## Run commands:

Execute the following command to start the FastAPI server:

- Run local dev with auto reloading with: `fastapi dev main.py --app app`
- Run for production `fastapi run main.py --app app`
- or in background mode `nohup fastapi run main.py --app app &> fastapi.log`
- Open a browser and navigate to `http://localhost:8000/docs` to see the Swagger UI.
- You can stop the process by executing - `pkill -f fastapi`

## Killing a running process on Windows:

As Administrator, execute the following:

```terminal
netstat -ano | findstr :<PORT>
taskkill /PID <PID> /F
```

The `<PID>` is the last column of the output of the first command :-)

## Auth: 
- See `settings_sample.json` example. 
- `disable_auth` controls if app should be authenticating requests or not. True by default
- `auth_portal_url` controls what portal the app should be using for authentication 
- `auth_group_id` optional param. Controls if an authenticated user should be a part of a specific group or not. If you want to set it, fetch the group id from the group url in portal. Example `https://mydomain.com/portal/home/group.html?id=12345677898d6fef8eebb#overview`
- `auth_sample.py` can be a helpful script for testing auth locally without a widget or frontend.  

## Docker Locally:

The Docker build automatically selects the best wheel from `dist/`:
a Nuitka-compiled platform-specific Linux wheel if available, otherwise the
pure-Python wheel. To produce a `manylinux`-tagged wheel, set
`GAIT_MANYLINUX=manylinux_2_28` when building inside a manylinux container;
without it the wheel carries a plain `linux_*` tag.
To build a Linux binary wheel before the Docker image:

```terminal
# From the repo root — requires nuitka, ordered-set, hatchling, build installed
GAIT_BUILD_BINARY=1 python -m build --wheel --no-isolation
# Then build the Docker image as usual
docker build -t gait-fastapi -f fastapi/Dockerfile .
```

### Docker Volume:

- `docker run -it --rm --name gait-fastapi -p 8000:8000 -v ${HOME}/data:/data gait-fastapi`
- To not download everytime the embedding weights, you can commit the container to an image `docker commit <container-id> gait-fastapi:<your-tag>`
- You can find the container id with `docker ps -a`
- Run the container with `docker run -it --rm --name gait-fastapi -p 8000:8000 -v ${HOME}/data:/data gait-fastapi:<your-tag>`
- Go to `localhost:8000/docs` and check the docker logs to confirm its working

### Manual upload of weights:

- Copy *.json files from prepare existing locations output (Pro project path example: `C:\Users\dre11620\Documents\ArcGIS\Projects\GAIT_Testing`) to example:
  `fastapi/layers` directory
- Build the container with `docker build -t gait-fastapi -f fastapi/Dockerfile .`
- Run with `docker run -p 8000:8000 -d --name gait-fastapi-container gait-fastapi`
- Go to `localhost:8000/docs` and check the docker logs to confirm its working

## Docker Cloud Deployment:

- See `AWSDeployment.md` or `AzureDeployment.md`

## S3 Folder Cache:

The fastapi server supports syncing with an S3 bucket for folders of embedding weights.

### Step 1 - Set the S3 env vars:

```dotenv
LAYERS_JSON=s3://yourbucket/yourfolder/fel.json
AWS_ACCESS_KEY_ID="asdadas"
AWS_SECRET_ACCESS_KEY="asdasdas"
```

### Step 2 - Set the S3 bucket folder structure:

```
my-bucket/
├── folder1/                    
│   ├── your_fel_layer.json
│   ├── your_fel_layer.npz           
│   ├── your_fel_layer0.json           
│   ├── your_fel_layer1.json 
│   └── your_fel_layer2.json          
│
├── folder2/                    
│   ├── your_fel_layer.json
│   ├── your_fel_layer.npz           
│   ├── your_fel_layer0.json           
│   ├── your_fel_layer1.json 
│   └── your_fel_layer2.json   
```

## Use VS Code Python Debugger with FastAPI:

- Open `main.py` of the FastAPI app
- Select the play button in the top right and choose `Python Debugger:Debug using launch.json`
- Create a launch.json that looks similar to this:

```
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Python Debugger: FastAPI",
            "type": "debugpy",
            "request": "launch",
            "module": "fastapi",
            "args": [
                "dev",
                "main.py", 
                "--app", "app"
            ],
            "cwd": "${workspaceFolder}/fastapi",
            "jinja": true, 
            "justMyCode": false
        }
    ]
}
```

- Set the python interpreter to your conda env with gait and fastapi installed by doing `CTRL+SHIFT+P` and typing `Python:Select Interpreter`
- Then select the play button in the top right and choose `Python Debugger:Debug using launch.json` which should open a debugger terminal
- You should now be able to place breakpoints in the GAIT fastapi code

## References

- https://medium.com/@rameshkannanyt0078/10-hidden-gem-libraries-to-supercharge-your-fastapi-projects-249f6decba05
- https://fastapi-mcp.tadata.com/getting-started/welcome
- https://huggingface.co/blog/lynn-mikami/fastapi-mcp-server