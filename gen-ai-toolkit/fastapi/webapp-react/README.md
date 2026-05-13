# GenAIToolkit-React

A front-end React-Vite web application interface for the GenAI Toolkit.

## Prerequisite

* Use Node v22+
* Earlier versions of Node may fail. Later versions may succeed but aren't tested.

`node -v`

## Instructions

### How to configure:

1. Navigate to `webapp-react/public/`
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
    - `map.basemap` - Configure a custom basemap. Supports multiple formats:
      - **String basemap name**: Use any Esri basemap name (e.g., `"dark-gray"`, `"topo-vector"`, `"streets-vector"`, `"satellite"`)
      - **VectorTileServer style URL or Local Path**: For custom vector tile basemaps with styling
        ```json
        {
          "styleUrl": "https://your-org.maps.arcgis.com/sharing/rest/content/items/{itemId}/resources/styles/root.json",
          "title": "Custom Basemap"
        }
        ```
      - **VectorTileServer service URL**: Direct link to a vector tile service
        ```json
        {
          "url": "https://basemaps.arcgis.com/arcgis/rest/services/World_Basemap_v2/VectorTileServer",
          "title": "World Basemap v2"
        }
        ```
      - **Portal item**: Load basemap from a specific ArcGIS Online organization
        ```json
        {
          "portalUrl": "https://your-org.maps.arcgis.com",
          "itemId": "basemap-item-id-here"
        }
        ```
    - `globalAliases` - Dictates field/column name->alias conversions which are applied universally to all table responses
    - `layers`: Defines some layer definition & rendering rules for specific layers returned by GenAI Toolkit. Layer name is dicated by `meta` property of the GenAI Response.

### How to build:

- `npm install`
- `npm run build`
- This creates fastapi/webapp-react/dist
  - If you already setup a `config.json` file in `/webapp-react/public/`, then it will have been copied to `dist/` during build time
  - If you have not setup `config.json` but have already built the app, then you will need to modify `config.json` inside of the `dist/` folder for it to take effect in the built application. Otherwise, you can modify the `config.json` inside of `/webapp-react/public/` then build the application again.

### How to serve built application from Fast API

`cd .. ; python main.py`

### How to access

Navigate to `/webapp-react/index.html` endpoint

## Custom Basemap
The application supports custom basemaps in addition to Esri's default basemaps. The default custom basemap (`/public/basemap-style/root.json`) was styled by Sam Tingle based on Esri's World Basemap v2.

### Network Dependency
Rendering the custom basemap style requires network access to arcgis.com and basemaps.arcgis.com. If the deployment environment does not have access to these domains, the basemap will fail to load. For this case, we recommend switching to an Esri default basemap.