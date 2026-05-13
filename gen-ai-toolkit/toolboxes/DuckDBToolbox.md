# DuckDB Toolbox

## Features to DuckDB

**Purpose:** Export feature layers from an ArcGIS Pro table of contents to a [DuckDB](https://duckdb.org/) spatial database for server-side querying and analysis.

**Parameters:**

| Parameter                     | Type          | Description                                          |
|-------------------------------|---------------|------------------------------------------------------|
| **Include Layer(s)**          | Feature Layer | Layers to include (optional - all if empty)          |
| **Exclude Layer(s)**          | Feature Layer | Layers to exclude (optional)                         |
| **DuckDB Path**               | File Path     | Output .ddb database file path (Advanced)            |
| **Overwrite Existing DuckDB** | Boolean       | Replace existing database (Advanced, optional)       |
| **Install Path**              | String        | DuckDB extension path (Advanced, default: "spatial") |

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
