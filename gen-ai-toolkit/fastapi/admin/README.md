# GenAI Toolkit Admin

## Prerequisite
* Use Node v22+
* Earlier versions of Node may fail. Later versions may succeed but aren't tested.

## Instructions

### How to build:
1. `npm install`
2. `npm run build`
3. This creates fastapi/admin/dist

### How to run from main
`cd .. ; python main.py`

### How to access
Navigate to `/admin` endpoint

## Configuration

### Configuration File

The admin application requires a `config.json` file in the `public` directory. You can copy `config-sample.json` as a starting point:

```bash
cp public/config-sample.json public/config.json
```

### Configuration Options

#### ArcGIS Settings

```json
{
  "arcgis": {
    "disableAuth": false,
    "appId": "YOUR_ARCGIS_APP_ID_HERE",
    "portalUrl": "https://myorganization.maps.arcgis.com",
    "requiredGroupId": "YOUR_GROUP_ID_HERE"
  }
}
```

- `disableAuth`: Completely disables authentication in this app
- `appId`: Your ArcGIS application ID for OAuth authentication
- `portalUrl`: The URL of your ArcGIS Portal
- `requiredGroupId`: Enables access-control via group membership checks for the provided Group ID

#### API Settings

```json
{
  "api": {
    "baseUrl": ""
  }
}
```

- `baseUrl`: The base URL for the API that the admin interface communicates with

#### API Base URL Examples

**Same domain (default behavior):**
```json
{
  "api": {
    "baseUrl": ""
  }
}
```
This will make API calls relative to the current domain (e.g., `/layer`, `/layers`, etc.)

**Different domain:**
```json
{
  "api": {
    "baseUrl": "https://api.example.com"
  }
}
```
This will make API calls to `https://api.example.com/layer`, `https://api.example.com/layers`, etc.

#### Header Settings
```json
{
  "header": {
    "title": "Gen AI Toolkit Admin Panel",
    "logo": {
      "src": "/admin/genaitoolkitlogo.svg",
      "alt": "Gen AI Toolkit Logo",
      "width": 32,
      "height": 30
    }
  }
}
```

- `title`: The text displayed in the admin panel header
- `logo.src`: Path to the logo image file
- `logo.alt`: Alternative text for the logo (accessibility)
- `logo.width`: Logo width in pixels
- `logo.height`: Logo height in pixels

### Complete Configuration Example

```json
{
  "arcgis": {
    "disableAuth": false,
    "appId": "YOUR_ARCGIS_APP_ID_HERE",
    "portalUrl": "https://myorganization.maps.arcgis.com",
    "requiredGroupId": "YOUR_GROUP_ID_HERE"
  },
  "api": {
    "baseUrl": "http://localhost:8000"
  },
  "header": {
    "title": "Gen AI Toolkit Admin Panel",
    "logo": {
      "src": "/admin/genaitoolkitlogo.svg",
      "alt": "Gen AI Toolkit Logo",
      "width": 32,
      "height": 30
    }
  }
}

```