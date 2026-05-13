---
icon: simple/esri
---

# GAIT Chat Widget for Experience Builder

If you haven't already follow the FastAPI **[quickstart guide](quickstart.md)** to install FastAPI and run it over HTTPS.

:material-alert: Run the FastAPI over HTTPS and be sure to open the https://localhost:8000/docs page at least once. Upon opening the first time it may give a warning that "Your connection is not private" if you are using self assigned certs. This is expected and can by bypassed in the browser by selecting `Advanced->Proceed Anyways`

## Contents

- [Requirements](#requirements)
- [Getting Started](#getting-started)
- [Widget Configuration](#widget-configuration)
- [Deployment](#deployment)
- [FAQ](#faq) 

## Requirements

- Node.js v22 LTS
- ArcGIS Experience Builder Developer Edition (v1.17 or v1.18)

## Getting Started

### Installation

1. Clone the repository:
   ```sh
   git clone <repository-url>
   cd gen-ai-toolkit-chat
   ```

2. Install dependencies and set up Experience Builder Developer Edition:
   ```sh
   npm install
   npm run setup -- 1.18
   ```

3. Start the development server:
   ```sh
   npm start
   ```

4. Access Experience Builder Developer Edition at <https://localhost:3001>

5. Configure initial settings:
   - Enter your Portal or Enterprise URL
   - Provide a Client ID ([setup instructions][client-id-guide])

6. Create or edit an Experience and add the GenAIToolkit Chat widget from the custom widgets section

### Using an Existing Experience Builder Installation

If you have an existing Experience Builder Developer Edition (v1.17 or v1.18) and would prefer to install the widget there instead, you can integrate this widget manually:

1. Copy `/src/widgets/gen-ai-toolkit-chat/` to your ExB installation at `/client/your-extensions/widgets/`
2. Copy `/webpack-override/widget-webpack-override.js` to `/client/webpack/widget-webpack-override.js` (replace existing)
3. Install dependencies: `npm install`
4. Restart your ExB Client and Server

The widget will appear in the custom widgets section.

## Widget Configuration

Configure the widget through the Experience Builder settings panel:

### Map Selection

- **Target Map Widget**: Select the map widget to connect with
- **Configure Layers** (optional): Customize field visibility and order for tabular displays

### FastAPI Connection

- **FastAPI Base URL**: URL endpoint for the Generative AI Toolkit FastAPI service
- **Enable FastAPI**: Automatically enabled when a URL is provided

### Geoprocessing Service (Optional)

- **GP Service URL**: Custom geoprocessing service for spatial filtering (overrides default `/fel_oid`)
- **GP Max Feature Count**: Maximum features when using GP service (default: 1000)
- **Default Use Extent**: Enable extent-based filtering by default

### Preset Prompts

Configure quick-access prompt chips for common queries. Click any chip to automatically send that prompt.

### Preferences

- **Welcome Prompt**: Customize the initial message displayed
- **Enable Header Display**: Show a custom header with the widget name

### Advanced Options

- **Query Batch Size**: Records fetched per server request for table data
- **Automatically Send Voice Prompts**: Submit speech-to-text prompts immediately after processing
- **Voice Input Grace Period**: Milliseconds of silence before stopping microphone input
- **Auto-submit Feedback**: Automatically submit feedback on service failures

### Header Styling

Customize header color and font properties (when header is enabled).

## Deployment

### Deploying to ArcGIS Enterprise

Requirements:

- ArcGIS Enterprise Portal 11.5 or 12.0

Follow the [Add Experience Builder Custom Widgets in ArcGIS Enterprise][enterprise-deploy] guide to compile, deploy, and register the widget.

## FAQ

**Q: Should I install Experience Builder if I already have it?**

A: Our setup script demonstrated above installs and configures ExB Dev Edition automatically. While you can maintain multiple installations, using the provided setup ensures correct configuration. See "Using an Existing Experience Builder Installation" above if you prefer to use your existing setup.

**Q: What versions are compatible?**

A: Experience Builder Developer Edition v1.17 and v1.18. For Enterprise deployments, Portal 11.5 and 12.0 are supported.

**Q: Where can I find the Client ID setup instructions?**

A: See the [Experience Builder Developer Edition Install Guide][client-id-guide] for Client ID creation steps.

[client-id-guide]: https://developers.arcgis.com/experience-builder/guide/install-guide/
[enterprise-deploy]: https://www.esri.com/arcgis-blog/products/arcgis-enterprise/developers/add-experience-builder-custom-widgets-in-arcgis-enterprise