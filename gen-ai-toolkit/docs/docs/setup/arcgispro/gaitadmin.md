---
icon: material/toolbox
---

# GAITAdmin Tool Reference
This toolbox prepares the knowledge base for the Generative AI Toolkit, serving as a bridge between your existing GIS data and AI-powered conversational analysis.

If you haven't already, install GAIT using the **[installation guide](../../installation.md)**.

### Key Capabilities
- **Manage Find Existing Location (FEL) queries**
- **Export feature data**
- **Process spatial queries using LLM (Large Language Model) technology**

## Dictionary 

- **FEL** stands for **F**ind **E**xisting **L**ocations - A system for semantic routing and spatial query generation
- **FEL0** - Routing queries to determine if a FEL1 (single layer) or FEL2 (dual layer) approach is needed
- **FEL1** - Single layer queries with optional WHERE clause filtering
- **FEL2** - Spatial relationship queries between two layers with distance or geometric relationships

## Available Tools

- [Add FEL0 Item](#add-fel0-item) - Add FEL0 routing examples to knowledge base
- [Add FEL1 Item](#add-fel1-item) - Add FEL1 single-layer query examples
- [Add FEL2 Item](#add-fel2-item) - Add FEL2 spatial query examples
- [Prepare Existing Locations](#prepare-existing-locations) - Generate complete metadata, hints, and embeddings
- [Update Existing Locations](#update-existing-locations) - Regenerate embeddings after manual modifications
- [Features to DuckDB](#features-to-duckdb) - Export feature layers to DuckDB database
- [Select Existing Locations](#select-existing-locations) - Execute natural language spatial queries
- [Prompt Locations Metadata](#prompt-locations-metadata) - Query layer metadata using natural language
- [Create Web Config File](#create-web-config-file) - Generate web application configuration files
- [Enable CIM on Layers](#enable-cim-on-layers) - Enable Cartographic Information Model on layers
- [Create Sample Credentials File](#create-sample-credentials-file) - Generate GIS credentials template file

---

### Add FEL0 Item

**Purpose:** Create FEL0 routing examples that train the system to classify queries as either FEL1 (single-layer) or FEL2 (dual-layer) spatial queries.

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| **Text** | String | Natural language description of the query type |
| **Layer 1** | Feature Layer | Primary layer for the query |
| **Layer 2** | Feature Layer | Secondary layer for FEL2 queries (optional) |
| **FEL0 Path** | File Path | Output JSON file path (Advanced) |

**Functionality:**

- Appends new routing examples to the FEL0 knowledge base JSON file
- Used during model training to classify incoming queries
- If Layer 2 is provided, classifies as a FEL2 query; otherwise FEL1

**Output Format:**

FEL1 route example:
```json
{
  "text": "Identify events by magnitude with last update > July 2025",
  "meta": {
    "layer1": "Events by Magnitude",
    "layer2": ""
  }
}
```

FEL2 route example:
```json
{
  "text": "Show all wells with entry date on Aug 1990 that are within 36.4 miles of discoveries",
  "meta": {
    "layer1": "Wells",
    "layer2": "Discoveries"
  }
}
```

**File System Support:** Supports local files, cloud storage (S3, Azure, GCS) via `get_filesystem()`

--- 

### Add FEL1 Item

**Purpose:** Add single-layer query examples to train the FEL1 semantic search model for attribute-based queries.

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| **Text** | String | Natural language description of the query |
| **Layer** | Feature Layer | Feature layer to query |
| **Where** | SQL Expression | SQL WHERE clause for filtering (auto-validated against selected layer) |
| **FEL1 Path** | File Path | Output JSON file path (Advanced) |

**Functionality:**

- Creates FEL1 instance from parameters and appends to knowledge base JSON
- Validates WHERE clause syntax against the selected layer
- Generates embeddings for semantic similarity matching
- Examples are used to find similar user queries at runtime

**Output Format:**

```json
{
  "text": "Find all events by magnitude with hours old from 51 to 149 or where depth between 2.7 and 11.3",
  "meta": {
    "layer": "Events by Magnitude",
    "where": "hoursOld BETWEEN 51 AND 149 or depth BETWEEN 2.7 AND 11.3"
  }
}
```

**Best Practices:**

- Include diverse query types covering different field combinations
- Use actual field names and realistic value ranges
- Aim for 50+ examples for robust semantic search
- WHERE clause should be valid SQL compatible with your data source

---

### Add FEL2 Item

**Purpose:** Add spatial relationship query examples to train the FEL2 semantic search model for multi-layer spatial queries.

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| **Text** | String | Natural language description of the spatial query |
| **Layer1** | Feature Layer | Primary feature layer |
| **Where1** | SQL Expression | Filter for Layer1 (optional) |
| **Layer2** | Feature Layer | Secondary feature layer |
| **Where2** | SQL Expression | Filter for Layer2 (optional) |
| **Spatial Relation** | Dropdown | Spatial relationship type |
| **Distance** | Linear Unit | Distance for `withinDistance` relation (optional) |
| **FEL2 Path** | File Path | Output JSON file path (Advanced) |

**Supported Spatial Relations:**

- `intersects` - Features that intersect geometrically
- `contains` - Layer1 features containing Layer2 features
- `within` - Layer1 features within Layer2 features
- `withinDistance` - Layer1 features within specified distance of Layer2 features

**Output Format:**

```json
{
  "text": "Identify all events by magnitude that are within 98.1 kilometers of discoveries",
  "meta": {
    "layer1": "Events by Magnitude",
    "where1": "",
    "layer2": "Discoveries",
    "where2": "",
    "relation": "withinDistance",
    "distance": 98.1,
    "unit": "kilometers"
  }
}
```

**Best Practices:**

- Include examples for each spatial relationship type
- Use realistic distance values when applicable
- Provide 50+ diverse examples for better semantic coverage
- Ensure both layers are spatially enabled in the same projection

---

### Create Web Config File

**Purpose:** Generate web application configuration files (`config.json`, `settings.json`) with layer renderers, aliases, popup templates, and application settings.

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| **Include Layer(s)** | Feature Layer | Layers to include in config (optional - all if empty) |
| **Exclude Layer(s)** | Feature Layer | Layers to exclude from config (optional) |
| **Config Path** | Folder Path | Output directory for config files (Advanced) |

**Generated Files:**

**1. `config-webapp-react.json` (React Frontend Config)**
Contains web UI configuration:
```json
{
  "debug": true,
  "speechRecognition": {
    "autoSend": true,
    "gracePeriodMs": 1500
  },
  "portal": {
    "portalUrl": "https://www.arcgis.com",
    "clientId": ""
  },
  "api": {
    "baseUrl": "http://localhost:8000"
  },
  "header": {
    "title": "Project GeoAgent",
    "placeholder": "What do you want to see?"
  },
  "map": {
    "defaults": {
      "center": [longitude, latitude],
      "zoom": 14
    }
  },
  "layers": {
    "LayerName": {
      "displayField": "field_name",
      "aliases": { "field_name": "Alias" },
      "popupTemplate": { ... },
      "renderer": { ... }
    }
  }
}
```

**2. `config-admin.json` (Admin Panel Config)**
Admin configuration for application management

**3. `settings.json` (Backend Config)**
FastAPI server configuration:
```json
{
  "title": "Project GeoAgent",
  "version": "0.1",
  "chat_json": "path/to/Chat.json",
  "skills_path": "path/to/Skills",
  "routes_json": "path/to/Routes.json",
  "layers_json": "path/to/layers.json",
  "llm_model_name": "azure/gpt-4.1",
  "emb_model_name": "multi-qa-mpnet-base-cos-v1",
  "crs_inp": "EPSG:4326",
  "crs_out": "EPSG:4326",
  "geometry": "geometry",
  "objectid": "OBJECTID",
  "num_fel0": 5,
  "num_fel1": 5,
  "num_fel2": 5,
  "layers_list": [
    {
      "layers_json": "path/to/layers.json",
      "layers_name": "Project"
    }
  ]
}
```

**Functionality:**

- Extracts current map extent and calculates Web Mercator zoom level
- Parses CIM renderer information for each layer
- Creates field aliases and popup templates from layer metadata
- Supports renderer types: Simple, Unique Value, Class Breaks
- Reads layer symbology from Cartographic Information Model (CIM)

**Environment Variables Used:**

- `GAIT_HOME` - Base directory for output files (defaults to project home)
- `LLM_MODEL_NAME` - LLM model identifier
- `EMB_MODEL_NAME` - Embedding model identifier
- `AZURE_API_DEPLOYMENT` - Azure deployment name (fallback)

---

### Enable CIM on Layers

**Purpose:** Enable Cartographic Information Model (CIM) editing on feature layers in the ArcGIS Pro project.

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| **Include Layer(s)** | Feature Layer | Layers to process (optional - all if empty) |
| **Exclude Layer(s)** | Feature Layer | Layers to exclude from processing (optional) |

**Functionality:**

- Uses [ArcPy CIM Access API](https://pro.arcgis.com/en/pro-app/latest/arcpy/mapping/python-cim-access.htm) to modify layers
- Clears the OID field alias to enable full CIM editing
- Applies changes to selected feature layers in the table of contents
- Supports cancellation via ArcGIS Pro UI

**Use Cases:**

- Preparing layers for CIM-based symbology customization
- Enabling advanced cartographic features in the project
- Resetting layer definitions for programmatic access

---

### Features to DuckDB

**Purpose:** Export feature layers from an ArcGIS Pro table of contents to a [DuckDB](https://duckdb.org/) spatial database for server-side querying and analysis.

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| **Include Layer(s)** | Feature Layer | Layers to include (optional - all if empty) |
| **Exclude Layer(s)** | Feature Layer | Layers to exclude (optional) |
| **DuckDB Path** | File Path | Output .ddb database file path (Advanced) |
| **Overwrite Existing DuckDB** | Boolean | Replace existing database (Advanced, optional) |
| **Install Path** | String | DuckDB extension path (Advanced, default: "spatial") |

**Functionality:**

- Exports each feature layer to a separate DuckDB table
- Automatically installs and loads DuckDB spatial extension
- Converts ArcGIS field types to compatible pandas/DuckDB types
- Creates spatial indices for performance optimization
- Stores spatial reference information for coordinate transformations
- Samples data with 50% random selection for large datasets
- Exports WKB geometry for compatibility

**Field Type Mapping:**
```
SmallInteger → Int16
Integer → Int32
Single → float32
Double → float64
String → string
Date → datetime64[ns]
```

**Generated Schema:**

- `sp_ref` table - Stores spatial reference (WKID, WKT definition)
- Layer tables - One table per feature layer with geometry column
- Spatial indices - RTREE indices on geometry column for performance

**Performance Notes:**

- Creates RTREE spatial index automatically for each table
- Supports large datasets through streaming cursor approach
- Uses 50% random sampling for value collection (memory efficient)
- Progress bar shows processing status
- Can be cancelled mid-execution via ArcGIS Pro UI

**Reference:** [DuckDB Spatial Joins](https://duckdb.org/2025/08/08/spatial-joins.html)

---

### Prepare Existing Locations

**Purpose:** Generate comprehensive metadata, field hints, and embeddings for feature layers to enable semantic search and LLM-based query generation.

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| **Include Layer(s)** | Feature Layer | - | Layers to include (optional - all if empty) |
| **Exclude Layer(s)** | Feature Layer | - | Layers to exclude (optional) |
| **Max Records Method** | Dropdown | COUNT | SQL clause method: TOP, LIMIT, or COUNT |
| **Max Records Read** | Long | 10,000 | Maximum records to sample per layer |
| **Max Values Per Field** | Long | 50 | Distinct values to include per field |
| **Max FEL Samples** | Long | 100 | Number of FEL examples to generate |
| **Title Threshold** | Double | 0.8 | % of title case words (0.0-1.0) to trigger LIKE hints |
| **Exclude Field Patterns** | Regex List | - | Regex patterns for fields to exclude |
| **Aliases** | Pattern Table | - | Pattern → Replacement pairs for field aliases |
| **Generate** | Dropdown | Full Knowledge Base | Generation mode (Advanced) |
| **Metadata Path** | File Path | Project.json | Output JSON file path |
| **Embedding Name or Path** | String | multi-qa-mpnet-base-cos-v1 | Embedding model identifier |

**Generation Modes:**

- **Full Knowledge Base** - Metadata + FEL examples + embeddings
- **Only Metadata** - Metadata and field information only
- **Only Examples** - Generate FEL examples and embeddings (requires existing metadata)
- **Only Embeddings** - Regenerate embeddings for existing metadata

**Output Format:**

The generated JSON contains comprehensive layer and field metadata:

```json
{
  "layers": [
    {
      "name": "Events by Magnitude",
      "alias": "events by magnitude",
      "stype": "Point",
      "display": "event_id",
      "uri": "path/to/layer",
      "hints": ["Layer description from metadata"],
      "columns": [
        {
          "name": "magnitude",
          "alias": "magnitude",
          "dtype": "Double",
          "utype": null,
          "minmax": [0.5, 8.5],
          "keyval": {},
          "hints": [
            "Range is from 0.5 to 8.5"
          ],
          "values": ["3.2", "4.1", "5.3"]
        }
      ]
    }
  ],
  "fel0": [...],
  "fel1": [...],
  "fel2": [...],
  "embeddings": {...}
}
```

**Metadata Extraction:**

- **Layer metadata**: Summary from layer properties, ArcGIS Metadata, or REST endpoints
- **Field descriptions**: From field aliases and metadata XML
- **Domains**: Coded Value and Range domains automatically extracted
- **Value ranges**: Min/max for numeric fields from domains
- **Sample values**: Random sampling of actual field values from data
- **Hints**: Automatically generated based on field characteristics:
  - Field type casting requirements (INTEGER fields)
  - Case sensitivity (UPPER/LOWER/LIKE)
  - Domain value mappings
  - Range boundaries

**Field Analysis:**

- Excluded field types: OID, GUID, GlobalID, Geometry
- Excluded field names: Shape fields, metadata fields, coordinate fields
- Title case detection for string values (configurable threshold)
- Numeric value rounding to remove precision artifacts

**Environment Variables:**

- `EMB_MODEL_NAME` - Override embedding model from environment

**Processing Features:**

- Supports local feature classes and web layers
- Automatic domain lookup from geodatabase
- Metadata extraction from multiple sources
- Progress bar with cancellation support
- Memory-efficient streaming for large datasets

---

### Prompt Locations Metadata

**Purpose:** Use natural language to query layer metadata and get AI-generated responses about available data, fields, and query patterns.

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| **Prompt** | String | Natural language question about the layers |
| **Metadata Path** | File Path | Path to prepared layers metadata JSON (Advanced) |
| **Model** | String | LLM model identifier (Advanced) |

**Example Queries:**

- "List all the layers"
- "List 3 examples of querying the wells layer"
- "What fields are available in the events layer?"
- "Describe the spatial types of all layers"
- "Show me field value ranges"

**Functionality:**

- Loads prepared layer metadata from JSON file
- Uses an Agent with system prompt to understand layer structure
- Generates contextual responses based on layer definitions
- Renders response as HTML in default web browser
- Supports markdown formatting in responses

**System Prompt Template:**
```
You are an expert GIS analyst. You will be provided with a user prompt
and a description of GIS layers.

The following are the GIS layers with their shape types and field information:
[LAYERS]

Instructions:
- Understand the user's prompt and identify relevant GIS layers and fields.
- Make sure that sample questions do not contain aggregate functions
  like summation, average, min, max, count, etc.
- Make sure to NOT add any markdown, HTML, or code blocks in your response.

Now, answer the user prompt based on the above GIS layers.
```

**Environment Variables:**

- `LLM_NODE_NAME` - LLM model identifier (defaults to `azure/{AZURE_API_DEPLOYMENT}`)
- `AZURE_API_DEPLOYMENT` - Azure deployment fallback (defaults to `gpt-4.1`)

**Output:**

- Response displayed in HTML browser window
- Markdown rendering for formatted output

---

### Select Existing Locations

**Purpose:** Process natural language spatial queries using LLM and execute them against feature layers with automatic layer selection and zooming.

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| **Prompt** | String | Natural language spatial query |
| **Metadata Path** | File Path | Prepared layers metadata JSON (Advanced) |
| **LLM Model** | String | LLM model identifier (Advanced) |
| **Embedding Model or Path** | String | Embedding model identifier (Advanced) |
| **Use URI Rather Than Name** | Boolean | Use layer URI instead of name for selection (Advanced) |
| **Execute FEL Query** | Boolean | Automatically execute query results (Advanced) |

**Functionality:**

1. **Query Classification**: Determines if query is FEL1 (single-layer) or FEL2 (spatial)
2. **Layer Selection**: Uses semantic search to find relevant layers
3. **Query Execution**: Generates and runs appropriate SQL WHERE clause or spatial query
4. **Result Selection**: Highlights matching features in the map
5. **Zoom**: Automatically zooms to selected features if map view is active

**FEL1 Query Execution (Single Layer):**
```python
SelectLayerByAttribute(layer, "NEW_SELECTION", where_clause)
```

**FEL2 Query Execution (Spatial Join):**
```python
# 1. Apply WHERE filters to both layers if specified
SelectLayerByAttribute(layer1, "NEW_SELECTION", where1)
SelectLayerByAttribute(layer2, "NEW_SELECTION", where2)

# 2. Perform spatial selection
SelectLayerByLocation(
    layer1,
    spatial_relationship,  # INTERSECT, CONTAINS, WITHIN, etc.
    layer2,
    search_distance,
    "SUBSET_SELECTION"
)

# 3. Clear Layer2 selection if needed
SelectLayerByAttribute(layer2, "CLEAR_SELECTION")
```

**Supported Spatial Relations for FEL2:**

- `intersects` - Features that touch or overlap
- `contains` - Layer1 features that contain Layer2 features
- `within` - Layer1 features within Layer2 features
- `withinDistance` - Layer1 features within specified distance of Layer2 features
- `near` - Features within distance using geodesic measurement
- Negated versions: `notIntersects`, `notContains`, `notWithin`, `notWithinDistance`

**Example Queries:**

- "Show me all wells completed in 1990" (FEL1)
- "Find events within 50 km of discoveries" (FEL2 with withinDistance)
- "Which wells are within the lease boundary?" (FEL2 with within)

**Environment Variables:**

- `LLM_MODEL_NAME` - LLM model identifier (defaults to `azure/{AZURE_API_DEPLOYMENT}`)
- `EMB_MODEL_NAME` - Embedding model (defaults to `multi-qa-mpnet-base-cos-v1`)
- `AZURE_API_DEPLOYMENT` - Azure deployment fallback

**Behavior:**

- Uses FELEmb embedding index for semantic search
- Queries are cached for performance via litellm caching
- Progress messages show in ArcGIS Pro messages window
- Errors reported clearly if query cannot be matched or executed
- Respects layer visibility and definition queries

---

### Update Existing Locations

**Purpose:** Regenerate vector embeddings after manually editing FEL0, FEL1, or FEL2 JSON example files.

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| **Metadata Path** | File Path | Path to prepared layers metadata JSON |
| **Embedding Name or Path** | String | Embedding model identifier |

**Functionality:**

- Loads existing metadata JSON with manually-modified example files
- Extracts text from all FEL examples (FEL0, FEL1, FEL2)
- Regenerates vector embeddings using specified embedding model
- Saves updated .npz embedding files
- Preserves all metadata and layer information

**When to Use:**

- After manually adding/editing examples in JSON files
- When switching embedding models
- After correcting example queries or descriptions
- To rebuild semantic search indices

**Process:**
```python
kbase = KBase(os.path.dirname(meta_path))
encoder = EncoderLocal(model_name_or_path=emb_model)
for level in (0, 1, 2):
    kbase.load_fel(level)
    fel_data = getattr(kbase, f"fel{level}")
    if fel_data and fel_data.text_meta:
        fel_data.embeddings = encoder.encode_document([tm.text for tm in fel_data.text_meta])
        kbase.dump_fel(level)
```

**File Structure:**

The metadata JSON includes embedded .npz files:

- `fel0_embeddings.npz` - FEL0 routing embeddings
- `fel1_embeddings.npz` - FEL1 single-layer query embeddings
- `fel2_embeddings.npz` - FEL2 spatial query embeddings

**Environment Variables:**

- `EMB_MODEL_NAME` - Default embedding model from environment

---

### Create Sample Credentials File

**Purpose:** Generate a template GIS credentials JSON file for storing authentication details for web services and GIS portals.

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| **Path** | File Path | Output JSON file path |

**Functionality:**

- Creates a template credentials file in JSON format
- Default location: project home folder with filename `gis_credentials.json`
- Provides example structure for multiple GIS services
- Includes portal URL, username, and password fields
- Supports multiple service endpoints in a single file

**Generated File Structure:**

```json
{
  "https://gisportal.com/server/rest/services/foobar/MapServer": {
    "portal_url": "https://myportal.com/portal",
    "username": "foobar",
    "password": "foobar-secret-password"
  }
}
```

**Usage:**

1. Run the tool to generate a template credentials file
2. Edit the file with actual GIS service URLs, portal URLs, and credentials
3. Set the `GIS_CREDENTIALS_PATH` environment variable to point to this file
4. Use credentials in scripts and tools that access GIS web services

**Security Notes:**

- Store credentials file in a secure location
- Restrict file permissions to prevent unauthorized access
- Consider using environment variables or secure credential managers
- Never commit credentials to version control
- Use separate credentials for development and production

**Environment Variables:**

- `GIS_CREDENTIALS_PATH` - Set to the path of your credentials file

---