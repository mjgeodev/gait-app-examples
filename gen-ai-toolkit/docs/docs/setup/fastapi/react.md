---
icon: material/react
---

# React 
GAIT comes with a React web app interface. 

If you haven't already follow the FastAPI **[quickstart guide](quickstart.md)** to install FastAPI.

## Prerequisite

* Use Node v22+
* Earlier versions of Node may fail. Later versions may succeed but aren't tested.
* Check the version with `node -v`

## Quick Install 
- GAIT comes with a prebuilt react app stored at `react-dist/webapp-react-build.tar.gz`
- Unzip its contents to `fastapi/webapp-react/dist`
- After unzipping make sure the `fastapi/webapp-react/dist` folder has your `config.json` within it (see next section for more details on config)

## Configuration

1. Navigate to `fastapi/webapp-react/public/`
2. Copy `config-sample.json` into a file called `config.json`
3. Update the values wherever needed.
    - `api.baseUrl` - the base URL of your Gen AI Toolkit API. Expects a `/chat` endpoint to be accessible at this host.
    - `speechRecognition`
      - `speechRecognition.autoSend` - Whether to automatically send prompts after the voice input is done listening
      - `speechRecognition.gracePeriodMs` - How many milliseconds of silence before the voice input stops listening
      - `speechRecognition.language` - The language code which dictates what language the voice input should listen for
    - `header.title` - App branding title
    - `header.placeholder` - Prompt Bar placeholder
    - `header.logo` - Configure a custom logo for the app
      - `header.logo.src` - File path to img file (.svg or .png preferred)
      - `header.logo.alt` - Custom alt text for accessibility
      - `header.logo.width` - Custom width for the logo. Keep in mind that height is fixed to 32px to fit within header bar
    - `map.defaults` - Default center and zoom when app first starts and when "Clear All" is used to reset the app
    - `globalAliases` - Dictates field/column name->alias conversions which are applied universally to all table responses
    - `layers`: Defines some layer definition & rendering rules for specific layers returned by GenAI Toolkit. Layer name is dicated by `meta` property of the GenAI Response.

## Local Developer install
- `npm install`
- `npm run build`
- This creates fastapi/webapp-react/dist
  - If you already setup a `config.json` file in `/webapp-react/public/`, then it will have been copied to `dist/` during build time
  - If you have not setup `config.json` but have already built the app, then you will need to modify `config.json` inside of the `dist/` folder for it to take effect in the built application. Otherwise, you can modify the `config.json` inside of `/webapp-react/public/` then build the application again.

## How to access
Restart the FastAPI app and navigate to `localhost:8000/webapp-react/`. A web GUI should appear
![React GUI](images/react.png){ width="1000" }