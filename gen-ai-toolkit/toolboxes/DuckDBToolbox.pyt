import os
import re
import tempfile

import arcpy
import duckdb
import pandas as pd
import pyarrow as pa


class Toolbox(object):
    def __init__(
            self,
    ):
        self.label = "DuckDBToolbox"
        self.alias = "DuckDBToolbox"
        self.tools = [DuckDBToFeatureLayer, FeatureLayersToDuckDB, FeatureLayersToDuckDBBatched]


class DuckDBToolBase(object):
    """Base class for DuckDB tools with shared functionality."""

    CIM_VERSION = "V3"

    EXCLUDE_NAMES = (
        "globalid",
        "shape_length",
        "shape_area",
        "shape__length",
        "shape__area",
        "st_area(shape)",
        "st_perimeter(shape)",
    )

    ARCGIS_TO_PANDAS = {
        "SmallInteger": "Int16",
        "Integer": "Int32",
        "Single": "float32",
        "Double": "float64",
        "String": "string",
        "Date": "datetime64[ns]",
        "OID": "Int32",
        "GUID": "string",
        "GlobalID": "string",
        "Blob": "object",
        "Raster": "object",
        "XML": "object",
    }

    def __init__(
            self,
    ):
        self.canRunInBackground = True

    def isLicensed(
            self,
    ):
        return True

    def updateParameters(
            self,
            parameters,
    ):
        return

    def updateMessages(
            self,
            parameters,
    ):
        return

    @staticmethod
    def _default_sp_ref():
        """Return the environment output coordinate system, defaulting to WGS84."""
        sp_ref = arcpy.env.outputCoordinateSystem
        if not sp_ref:
            sp_ref = arcpy.SpatialReference(4326)
            arcpy.AddMessage("Environment Output Coordinate System is not set. Using WGS84.")
        return sp_ref

    @staticmethod
    def _parse_layer_filters(include_text, exclude_text):
        """Parse semicolon-delimited include/exclude layer text into lists."""
        include = include_text.split(";") if include_text else []
        exclude = exclude_text.split(";") if exclude_text else []
        include = [_.replace("'", "") for _ in include]
        exclude = [_.replace("'", "") for _ in exclude]
        return include, exclude

    @staticmethod
    def _should_process(layer, include_layers, exclude_layers):
        """Return True if the layer should be exported."""
        if layer.isGroupLayer or layer.isBasemapLayer:
            return False
        if getattr(layer, "isBroken", False):
            return False
        if exclude_layers and layer.longName in exclude_layers:
            return False
        if include_layers and layer.longName not in include_layers:
            return False
        if not layer.isFeatureLayer:
            return False
        return True

    @classmethod
    def _describe_fields(cls, layer):
        """Extract field metadata for a layer, returning export-ready structures.

        :return: (oid_field, shp_field, fields, columns, dtypes)
        """
        desc = arcpy.Describe(layer)
        layer_cim = layer.getDefinition(cls.CIM_VERSION)
        oid_field = desc.OIDFieldName
        shp_field = desc.shapeFieldName

        exclude_names = {
            fd.fieldName.lower()
            for fd in layer_cim.featureTable.fieldDescriptions
            if not fd.visible
        } | set(cls.EXCLUDE_NAMES)
        exclude_names.discard(oid_field.lower())

        name_type = [
            (f.name, f.type) for f in desc.fields
            if f.type != "Geometry" and f.name.lower() not in exclude_names
        ]
        fields = [name for (name, _) in name_type]
        fields.append("SHAPE@WKB")
        columns = fields[:-1] + [shp_field]
        dtypes = {
            name: cls.ARCGIS_TO_PANDAS.get(dtype, "object")
            for name, dtype in name_type
        }
        return oid_field, shp_field, fields, columns, dtypes

    def _get_database_path_parameter(
            self,
    ):
        """Create database path parameter."""
        database_path = arcpy.Parameter(
            name="database_path",
            displayName="Database Path",
            direction="Input",
            datatype="GPString",
            parameterType="Required",
        )
        curr_proj = arcpy.mp.ArcGISProject("CURRENT")
        database_path.value = curr_proj.filePath.replace(".aprx", ".ddb")
        return database_path

    def _get_include_layer_parameter(
            self,
    ):
        """Create include layer(s) parameter."""
        include_layer = arcpy.Parameter(
            displayName="Include Layer(s)",
            name="include_layer",
            datatype="GPFeatureLayer",
            parameterType="Optional",
            direction="Input",
            multiValue=True
        )
        return include_layer

    def _get_exclude_layer_parameter(
            self,
    ):
        """Create exclude layer(s) parameter."""
        exclude_layer = arcpy.Parameter(
            displayName="Exclude Layer(s)",
            name="exclude_layer",
            datatype="GPFeatureLayer",
            parameterType="Optional",
            direction="Input",
            multiValue=True
        )
        return exclude_layer

    def _get_install_spatial_parameter(
            self,
    ):
        """Create install spatial parameter."""
        install_spatial = arcpy.Parameter(
            name="install_spatial",
            displayName="Install Spatial Name or Path",
            direction="Input",
            datatype="GPString",
            parameterType="Required",
            category="Advanced",
        )
        install_spatial.value = "spatial"
        return install_spatial

    def _get_batch_size_parameter(
            self,
            batch_size=100000,
    ):
        """Create batch size parameter."""
        batch_size_param = arcpy.Parameter(
            name="batch_size",
            displayName="Batch Size",
            direction="Input",
            datatype="GPLong",
            parameterType="Required",
            category="Advanced"
        )
        batch_size_param.value = batch_size
        return batch_size_param

    @staticmethod
    def _get_install_spatial(spatial):
        """Format spatial extension parameter with quotes if needed."""
        if spatial != "spatial":
            return f"'{spatial}'"
        return spatial

    def _connect_duckdb(
            self,
            db_path,
            spatial,
            read_only=True,
    ):
        """Connect to DuckDB and load spatial extension."""
        conn = duckdb.connect(db_path, read_only=read_only)
        spatial_param = self._get_install_spatial(spatial)
        # Load spatial extension
        try:
            conn.execute(f"INSTALL {spatial_param};")
        except Exception as e:
            arcpy.AddMessage(f"Spatial extension may already be installed: {e}")
        try:
            conn.execute("LOAD spatial;")
        except Exception as e:
            arcpy.AddError(f"Failed to LOAD spatial extension: {e}")
            try:
                conn.close()
            except Exception:
                # Suppress close errors to preserve original LOAD failure
                pass
            raise # Fail fast — spatial queries will not work without this
        return conn

    def _create_sp_ref_table(
            self,
            conn,
            sp_ref,
    ):
        """Create a spatial reference lookup table."""
        wkid = sp_ref.factoryCode
        text = sp_ref.exportToString()
        arcpy.AddMessage(f"Exported feature in spatial reference ID: {wkid}")
        conn.execute("""
        CREATE OR REPLACE TABLE sp_ref (
            wkid INTEGER,
            text TEXT
        )
        """)
        conn.execute(
            "INSERT INTO sp_ref (wkid, text) VALUES (?, ?)",
            (wkid, text)
        )

    def _create_table_indices(
            self,
            conn,
            table_name,
            oid_field,
    ):
        """Create a primary key and spatial index for a table."""
        conn.execute(f"""
        ALTER TABLE {table_name} ADD PRIMARY KEY ({oid_field});
        CREATE INDEX {table_name}_rtree ON {table_name} USING RTREE (geometry);
        """)

    @staticmethod
    def _write_pdf_to_table(conn, table_name, shp_field, pdf, create=True):
        """Write a DataFrame to a DuckDB table with WKB geometry conversion.

        :param conn: DuckDB connection
        :param table_name: Name of the table
        :param shp_field: Name of the shape field containing WKB data
        :param pdf: Pandas DataFrame containing the data
        :param create: If True, create a new table; if False, insert into existing table
        """
        conn.register("pdf", pdf)
        try:
            if create:
                conn.execute(f"""
                CREATE OR REPLACE TABLE {table_name} AS
                SELECT * EXCLUDE({shp_field}),ST_GeomFromWKB({shp_field}) AS geometry
                FROM pdf;
                """)
            else:
                conn.execute(f"""
                INSERT INTO {table_name}
                SELECT * EXCLUDE({shp_field}),ST_GeomFromWKB({shp_field}) AS geometry
                FROM pdf;
                """)
        finally:
            conn.unregister("pdf")


class DuckDBToFeatureLayer(DuckDBToolBase):
    def __init__(
            self,
    ):
        super().__init__()
        self.label = "Query DuckDB Using SQL"
        self.description = "Execute a DuckDB SQL query and create a feature layer or table."

    def getParameterInfo(
            self,
    ):
        """Define parameters for the tool"""

        # Output Feature Class
        param0 = arcpy.Parameter(
            name="outputFC",
            displayName="outputFC",
            direction="Output",
            datatype=["Feature Layer", "Table"],
            parameterType="Derived")

        # Parameter 1: DB Path (FILE)
        database_path = arcpy.Parameter(
            displayName="Database Path",
            name="database_path",
            datatype="DEFile",
            parameterType="Required",
            direction="Input")
        database_path.filter.list = ["ddb", "duckdb"]
        curr_proj = arcpy.mp.ArcGISProject("CURRENT")
        database_path.value = curr_proj.filePath.replace(".aprx", ".ddb")

        # Parameter 2: SQL Statement (TEXT)
        sql_text = arcpy.Parameter(
            displayName="SQL Statement",
            name="sql_text",
            datatype="String",
            parameterType="Required",
            direction="Input")
        # https://pro.arcgis.com/en/pro-app/latest/arcpy/geoprocessing_and_python/parameter-controls.htm
        sql_text.controlCLSID = "{E5456E51-0C41-4797-9EE4-5269820C6F0E}"
        sql_text.value = "SELECT\n" \
                         "ST_AsWKB(geometry) AS SHAPE,\n" \
                         "OBJECTID AS OID,\n" \
                         "* EXCLUDE (geometry,OBJECTID)\n" \
                         "FROM ...\n" \
                         "LIMIT 1000"

        # Parameter 3: Output Map Layer Name (STRING)
        output_name = arcpy.Parameter(
            displayName="Output Layer or Table Name",
            name="output_name",
            datatype="String",
            parameterType="Required",
            direction="Input")
        output_name.value = "DuckDB"

        return [param0,
                sql_text,
                output_name,
                database_path,
                self._get_install_spatial_parameter(),
                ]

    def execute(
            self,
            parameters,
            messages,
    ):
        """Execute the DuckDB query and create a feature class"""
        arcpy.env.overwriteOutput = True

        sql_statement = parameters[1].valueAsText
        output_name = parameters[2].valueAsText
        db_path = parameters[3].valueAsText
        spatial = parameters[4].value

        sp_ref = self._default_sp_ref()

        # Create a feature class in the memory workspace
        workspace = "memory"
        fc = os.path.join(workspace, output_name)
        if arcpy.Exists(fc):
            arcpy.management.Delete(fc)

        last_symbology = None
        project = arcpy.mp.ArcGISProject('current')
        for layer in project.activeMap.listLayers():
            if layer.name == output_name:
                last_symbology = os.path.join(tempfile.mkdtemp(), output_name)
                layer.saveACopy(last_symbology)
                arcpy.AddMessage(f"Layer File {last_symbology}")
                break

        messages.addMessage(f"Connecting to DuckDB: {db_path}")

        conn = self._connect_duckdb(db_path, spatial, read_only=True)
        try:
            # Normalize whitespace and replace geometry column references with ST_AsWKB(geometry).
            sql_statement = sql_statement.replace("\n", " ")
            sql_statement = re.sub(r"\s+,\s+", ",", sql_statement)
            st_as_wkb = "ST_AsWKB(geometry) as SHAPE"
            sql_statement = re.sub(
                r"(?<=[ ,])(geom|geometry|shape|wkb)(?=[ ,])",
                st_as_wkb,
                sql_statement,
                flags=re.IGNORECASE,
            )

            messages.addMessage(f"Executing {sql_statement}")
            tab = conn.sql(sql_statement).fetch_arrow_table()
            row_count = tab.num_rows
            messages.addMessage(f"Found {row_count} row(s)")
            if row_count > 0:
                # Create Arrow schema with ESRI metadata for the SHAPE field
                metadata = {"esri.encoding": "WKB", "esri.sr_wkt": sp_ref.exportToString()}

                # Reconstruct schema with metadata on the SHAPE field.
                fields = []
                has_shape = False
                for field in tab.schema:
                    if field.name == "SHAPE":
                        fields.append(
                            pa.field("SHAPE",
                                pa.binary(),
                                nullable=field.nullable,
                                metadata=metadata))
                        has_shape = True
                    else:
                        fields.append(field)

                schema = pa.schema(fields)
                tab = tab.cast(schema)

                if has_shape:
                    messages.addMessage(f"Creating feature class: {output_name}")
                    arcpy.management.CopyFeatures(tab, fc)
                    if last_symbology:
                        parameters[0].symbology = f"{last_symbology}.lyrx"
                    messages.addMessage(f"Success! Feature class '{output_name}' created in memory workspace.")
                else:
                    messages.addMessage(f"Creating table: {output_name}")
                    arcpy.management.CopyRows(tab, fc)
                    messages.addMessage(f"Success! Table '{output_name}' created in memory workspace.")

                parameters[0].value = fc
            else:
                messages.addMessage("No rows returned.")
        finally:
            conn.close()


class FeatureLayersToDuckDB(DuckDBToolBase):
    def __init__(
            self,
    ):
        super().__init__()
        self.label = "Feature Layers to DuckDB"
        self.description = "Export feature layers to DuckDB tables"

    def getParameterInfo(
            self,
    ):
        return [
            self._get_include_layer_parameter(),
            self._get_exclude_layer_parameter(),
            self._get_database_path_parameter(),
            self._get_install_spatial_parameter(),
        ]

    def execute(
            self,
            parameters,
            _,
    ):
        arcpy.env.autoCancelling = False

        include_text = parameters[0].valueAsText
        exclude_text = parameters[1].valueAsText
        duckdb_path = parameters[2].valueAsText
        spatial = parameters[3].value

        sp_ref = self._default_sp_ref()
        include_layers, exclude_layers = self._parse_layer_filters(include_text, exclude_text)

        with self._connect_duckdb(duckdb_path, spatial, read_only=False) as conn:
            self._create_sp_ref_table(conn, sp_ref)

            curr_proj = arcpy.mp.ArcGISProject("CURRENT")
            for layer in curr_proj.activeMap.listLayers():
                if not self._should_process(layer, include_layers, exclude_layers):
                    continue
                if arcpy.env.isCancelled:
                    break

                layer_name = layer.name
                arcpy.SetProgressorLabel(f"Processing {layer_name}...")
                table_name = layer_name.replace(" ", "_").replace("\\", "_")

                oid_field, shp_field, fields, columns, dtypes = self._describe_fields(layer)

                with arcpy.da.SearchCursor(layer, fields, spatial_reference=sp_ref) as cursor:
                    pdf = pd.DataFrame(cursor, columns=columns).astype(dtypes, errors="ignore")

                if arcpy.env.isCancelled:
                    break

                self._write_pdf_to_table(conn, table_name, shp_field, pdf, create=True)
                self._create_table_indices(conn, table_name, oid_field)
                arcpy.AddMessage(f"Created Table {table_name}.")


class FeatureLayersToDuckDBBatched(DuckDBToolBase):
    """Export feature layers to DuckDB with batch processing for large datasets."""

    def __init__(
            self,
    ):
        super().__init__()
        self.label = "Feature Layers to DuckDB (Batched)"
        self.description = "Export feature layers to DuckDB tables with batch processing for large datasets"

    def getParameterInfo(
            self,
    ):
        return [
            self._get_include_layer_parameter(),
            self._get_exclude_layer_parameter(),
            self._get_database_path_parameter(),
            self._get_batch_size_parameter(100000),
            self._get_install_spatial_parameter(),
        ]

    def execute(
            self,
            parameters,
            _,
    ):
        arcpy.env.autoCancelling = False

        include_text = parameters[0].valueAsText
        exclude_text = parameters[1].valueAsText
        duckdb_path = parameters[2].valueAsText
        batch_size = parameters[3].value
        spatial = parameters[4].value

        sp_ref = self._default_sp_ref()
        include_layers, exclude_layers = self._parse_layer_filters(include_text, exclude_text)

        with self._connect_duckdb(duckdb_path, spatial, read_only=False) as conn:
            self._create_sp_ref_table(conn, sp_ref)

            curr_proj = arcpy.mp.ArcGISProject("CURRENT")
            for layer in curr_proj.activeMap.listLayers():
                if not self._should_process(layer, include_layers, exclude_layers):
                    continue
                if arcpy.env.isCancelled:
                    break

                layer_name = layer.name
                table_name = layer_name.replace(" ", "_").replace("\\", "_")

                oid_field, shp_field, fields, columns, dtypes = self._describe_fields(layer)

                result = arcpy.management.GetCount(layer)
                total_count = int(result.getOutput(0))

                if total_count == 0:
                    arcpy.AddMessage(f"Skipping {layer_name}: No features found.")
                    continue

                arcpy.SetProgressor("step", f"Exporting {layer_name}...", 0, total_count, batch_size)

                try:
                    rows = []
                    total_processed = 0
                    table_created = False

                    with arcpy.da.SearchCursor(layer, fields, spatial_reference=sp_ref) as cursor:
                        for pos, row in enumerate(cursor):
                            rows.append(row)

                            if len(rows) >= batch_size:
                                if arcpy.env.isCancelled:
                                    break

                                arcpy.SetProgressorPosition(pos)

                                pdf = pd.DataFrame(rows, columns=columns).astype(dtypes, errors="ignore")

                                self._write_pdf_to_table(conn, table_name, shp_field, pdf, create=not table_created)
                                table_created = True

                                total_processed += len(rows)
                                arcpy.SetProgressorLabel(
                                    f"Exported {total_processed}/{total_count} {layer_name}"
                                )
                                rows = []

                    if rows and not arcpy.env.isCancelled:
                        pdf = pd.DataFrame(rows, columns=columns).astype(dtypes, errors="ignore")

                        self._write_pdf_to_table(conn, table_name, shp_field, pdf, create=not table_created)
                        table_created = True
                        total_processed += len(rows)

                    if table_created:
                        self._create_table_indices(conn, table_name, oid_field)
                        arcpy.AddMessage(f"Created Table {table_name}: {total_processed} features exported.")
                    else:
                        arcpy.AddMessage(f"Skipped {layer_name}: No data exported.")

                    arcpy.SetProgressorLabel(f"Completed {layer_name}: {total_processed} features")

                finally:
                    arcpy.ResetProgressor()
