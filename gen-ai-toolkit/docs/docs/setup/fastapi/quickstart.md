---
icon: material/rocket-launch
---

# Using GAIT with FastAPI
GAIT can be used as a web service with FastAPI allowing access to LLM spatial queries within web apps like React and ArcGIS Experience Builder.

If you haven't already, install GAIT using the **[installation guide](../../installation.md)**.

## Setup 
### 1. Install FastAPI dependencies
Activate your GAIT python environment and then run the following 
```bash
# Windows
pip install ".[fastapi]"

# macOS/Linux
uv pip install ".[fastapi]"
```

### 2. Configure the service
- Create `.env` file (copy from `.env_sample`) or confirm you have the correct environment variables by following the **[installation guide](../../installation.md)**.
- Create `settings.json` (copy from `settings_sample.json`)
- In the `settings.json` be sure to set `layers_json` path to your Prepare Existing Locations output from ArcGIS Pro. The output of the Prepare Existing Locations is often referred to as the GAIT "Knowledge Base". If you haven't already, run Prepare Existing Locations using the **[GAITAdmin Toolbox](../arcgispro/quickstart.md)**.
- In the `settings.json` the chat, skills, and routes files will be auto generated upon running the FastAPI for the first time if they don't exist. 

### 3. Run the server
Run local dev with auto reloading with
```bash
fastapi dev main.py --app app
```
Run for production 
```bash
fastapi run main.py --app app
```
Run in background mode 
```bash 
nohup fastapi run main.py --app app &> fastapi.log
```
Or run with a simple python command 
```bash 
python main.py
```
You can stop the process by using CTRL+C or executing 
```bash 
pkill -f fastapi
```

### 4. Access the application
Open a browser and navigate to `http://localhost:8000/docs` to see the Swagger UI API documentation 

### 5. Confirm things are working 
Go to `http://localhost:8000/docs` and try a non spatial query on the `/chat` endpoint like 
```bash
Why is the Sky Blue?
```
Then try a simple spatial query about your data to the `/chat` endpoint like 
```bash
Show me all taxi trips with more than 7 passengers
```

---

## Router 
The FastAPI uses a custom LLM router functionality to decide what type of query the user is asking. It works by giving examples of type of questions a user would ask - these are called utterances. The first time you run the API, it will generate a template for you based on your data. 
```json 
{
  "routes": [
    {
      "name": "fel",
      "utterances": [
        "Find usa zipcode with post office name is equal to pensacola or 2023 total population is 614 containing taxi sample where ratecodeid = 4",
        "Show me all usa zipcode where post office name is not blank or where 2023 total population between 115 and 280",
      ],
      "description": "Find Existing Locations",
      "score_threshold": 0.5
    },
  ]
}
```
Additionally, you have the ability to control how the router flows. For example, you could have a custom weather agent that is specific to weather queries. 

See the `{your_project_name}Routes.json` in `layers_json` and the Flow section in [Concepts](../../concepts/index.md) for more details.

---

## Authentication
See `settings_sample.json` for an example configuration.

- **`disable_auth`** – Enable/disable request authentication (default: `true`)
- **`auth_portal_url`** – Portal URL used for authentication
- **`auth_group_id`** – Require users to belong to a specific portal group. Example group URL: `https://mydomain.com/portal/home/group.html?id=12345677898d6fef8eebb#overview` where the id would be `12345677898d6fef8eebb`
- **`fastapi/auth_sample.py`** – Local auth testing script (no frontend required)

--- 

## Docker
The FastAPI app can be built into a Docker image for deployment. 
Build the container with 
```bash
docker build -t gait-fastapi -f fastapi/Dockerfile . 
```
Run the container. We can use a volume mount to allow the docker image to copy over layers_json files. Be sure to update the paths in the settings.json accordingly. 
```bash 
docker run -p 8000:8000 -v ${HOME}/data:/data -d --name gait-fastapi-container gait-fastapi
```
Check to see running containers with 
```bash 
docker ps -a
```
Go to `localhost:8000/docs` and check the docker logs to confirm its working

--- 

## S3 Knowledge Base Folder 

The FastAPI server supports syncing with a cloud bucket for storing layers_json files.

### 1. Install desired dependencies
Windows 
```bash
pip install ".[s3fs]"   
```
Mac/Linux
```bash
uv pip install ".[s3fs]"    
```

### 2. Set the S3 env vars

```dotenv
AWS_ACCESS_KEY_ID="asdadas"
AWS_SECRET_ACCESS_KEY="asdasdas"
```
Edit the settings.json file
```bash
layers_json=s3://yourbucket/yourfolder/fel.json
```

### 3. Set the S3 bucket folder structure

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

## Running FastAPI on HTTPS
Running FastAPI on HTTPS is required for the ExB application. There are two ways add HTTPS - cert key paths or using a reverse proxy. For production valid (i.e. not self assigned) SSL certificates are recommended. 
### Uvicorn SSL Certs 
- At the very bottom of the FastAPI main.py file there is commented out code for passing in a ssl_certfile and ssl_keyfile. These paths would need to be updated to point to your cert files.
- To generate your own self assigned ssl certs, run the following 
```bash
openssl req -x509 -nodes -days 120 -newkey rsa:2048 -keyout privkey.pem -out cert.pem
```
- Then update the code to point to these cert files 
```python 
uvicorn.run(
        app=app,
        host="0.0.0.0",
        port=8000,
        log_level=logging.INFO,
        log_config=None,
        ssl_certfile="path/to/your/cert.pem",
        ssl_keyfile="path/to/your/privkey.pem"
    )
```
Restart the FastAPI and confirm you can access it over https://localhost:8000. 

:material-alert: It may give a warning that "Your connection is not private" if you are using self assigned certs. This is expected and can by bypassed in the browser by selecting `Advanced->Proceed Anyways`

### Reverse Proxy
- Another option is using a reverse proxy to route HTTPS traffic. There are many options and many can be run in a docker containers. This example uses Caddy on Windows. 
- First download Caddy ("caddy_2.10.2_windows_amd64.zip") from GitHub releases page https://github.com/caddyserver/caddy/releases
- Unzip the folder and extracted to your home path - `C:\Users\<username>\caddy`
- Then add `C:\Users\<username>\caddy` to your system PATH env vars so you can use it from cmd line with `caddy -h` command for example 
- Then create a file called `Caddyfile` with the contents
```bash
localhost:443 {
    reverse_proxy localhost:8000
}
```
- Run with 
```bash
caddy run --config Caddyfile
```
- After running the Caddyfile, you should now be able to access the FastAPI app over https://localhost:8000

:material-alert: It may give a warning that "Your connection is not private" if you are using self assigned certs. This is expected and can by bypassed in the browser by selecting `Advanced->Proceed Anyways`

--- 

Now that you have FastAPI running, configure a frontend by using [React](react.md) or [ExB](exb.md)