# -*- coding: utf-8 -*-

import json
import os
import random
import re
import xml.etree.ElementTree as ET
import xml.parsers.expat
from collections import Counter
from typing import List, Optional

import arcpy
import requests
from arcgis import GIS
from arcgis.features import FeatureLayerCollection
from felembeddings import generate_embeddings
from gait import (
    Column,
    FEL,
    FELTextMeta,
    KBManager,
    Layer,
    Layers,
)
from _layer_utils import should_skip_layer


def _safe_fromstring(xml_bytes):
    """Parse XML with DOCTYPE/ENTITY declarations rejected.

    Mitigates XXE (XML External Entity) and billion-laughs attacks by
    using :mod:`xml.parsers.expat` directly to reject real DOCTYPE and
    ENTITY declarations at the parser level.  Unlike a substring scan
    this only fires on actual DTD syntax, not on occurrences inside
    comments, CDATA sections, or text content.  Expat handles all XML
    encodings (UTF-8/16/32, with or without BOM) natively.

    :param xml_bytes: XML content as bytes or str.
    :return: Root :class:`xml.etree.ElementTree.Element`.
    :raises ValueError: If the document contains a DOCTYPE or ENTITY declaration.
    """
    raw = xml_bytes if isinstance(xml_bytes, bytes) else xml_bytes.encode("utf-8")

    # Validate with a raw expat parser — handlers trigger only on real DTD syntax.
    checker = xml.parsers.expat.ParserCreate()

    def _reject_doctype(*_args, **_kwargs):
        raise ValueError("DOCTYPE declarations are not allowed")

    def _reject_entity(*_args, **_kwargs):
        raise ValueError("ENTITY declarations are not allowed")

    checker.StartDoctypeDeclHandler = _reject_doctype
    checker.EntityDeclHandler = _reject_entity
    checker.Parse(raw, True)

    return ET.fromstring(xml_bytes)


class FELPrepare:
    """Tool for preparing existing locations for feature extraction.

    This class provides functionality to analyze geospatial layers and their columns,
    extracting metadata, field information and sample values to prepare data for
    feature extraction and analysis.

    Attributes
    ----------
    label : str
        The label for this tool ("Prepare Existing Locations").
    description : str
        The description for this tool.
    layers : list
        List of Layer objects containing processed layer information.
    exclude_types : tuple
        Field types to exclude from processing.
    exclude_names : tuple
        Field names to exclude from processing.
    max_method : str
        Method for limiting record selection ("COUNT", "TOP", "LIMIT").
    max_records : int
        Maximum number of records to process.
    max_samples : int
        Maximum number of FEL samples to generate.
    max_values : int
        Maximum number of unique values to collect per field.
    title_threshold : float
        Threshold for determining title case dominance (0.0-1.0).
    """

    def __init__(
        self,
    ):
        """Initialize the FELPrepare instance with default settings."""
        self.label = "03 - Prepare Existing Locations"
        self.description = "Prepare Existing Locations"
        self.layers = []
        self.exclude_types = (
            "oid",
            "guid",
            "globalid",
            "geometry",
            "blob",
            "raster",
            "xml",
        )
        self.exclude_names = (
            "globalid",
            "shape",
            "shape_length",
            "shape_area",
            "shape__length",
            "shape__area",
            "st_area(shape)",
            "st_perimeter(shape)",
            "createdby",
            "createddate",
            "editedby",
            "editeddate",
            "modifiedby",
            "modifieddate",
            "created_by",
            "created_date",
            "edited_by",
            "edited_date",
            "modified_by",
            "modified_date",
            "lon",
            "lat",
            "longitude",
            "latitude",
            "point_x",
            "point_y",
        )
        self.type_mapping = {
            "String": "VARCHAR",
            "SmallInteger": "SMALLINT",
            "Integer": "INTEGER",
            "BigInteger": "BIGINT",
            "Single": "REAL",
            "Double": "DOUBLE",
            "Float": "FLOAT",
            "Date": "DATE",
            "DateTime": "TIMESTAMP",
            "Boolean": "BOOLEAN",
            "Geometry": "GEOMETRY",
        }
        self.max_method = "COUNT"
        self.max_records = 10000
        self.max_samples = 100
        self.max_values = 50
        self.title_threshold = 0.8  # Percentage of title case words to consider
        self._round_range = 7
        self._add_message = True  # Set to True to enable debug messages
        self._gis: Optional[GIS] = None
        self._gis_dict: Optional[dict[str, dict]] = None

    def getParameterInfo(
        self,
    ) -> List[arcpy.Parameter]:
        """Define and return the parameter information for the ArcGIS tool.

        Returns
        -------
        List of arcpy.Parameter objects defining the tool's parameters.
        """
        include_layer = arcpy.Parameter(
            displayName="Include Layer(s)/Table(s)",
            name="include_layer",
            datatype=[
                "GPFeatureLayer",
                "GPTableView",
                "GPMapServerLayer",
                "GPFeatureRecordSetLayer",
                "GPInternetTiledLayer",
            ],
            parameterType="Optional",  # Parameter is optional
            direction="Input",
            multiValue=True,  # Allows selecting multiple layers
        )

        exclude_layer = arcpy.Parameter(
            displayName="Exclude Layer(s)/Table(s)",
            name="exclude_layer",
            datatype=[
                "GPFeatureLayer",
                "GPTableView",
                "GPMapServerLayer",
                "GPFeatureRecordSetLayer",
                "GPInternetTiledLayer",
            ],
            parameterType="Optional",  # Parameter is optional
            direction="Input",
            multiValue=True,  # Allows selecting multiple layers
        )

        max_values = arcpy.Parameter(
            name="max_values",
            displayName="Max Values Per Field",
            direction="Input",
            datatype="GPLong",
            parameterType="Required",
        )
        max_values.value = self.max_values

        max_records = arcpy.Parameter(
            name="max_records",
            displayName="Max Records Read",
            direction="Input",
            datatype="GPLong",
            parameterType="Required",
        )
        max_records.value = self.max_records

        # Required parameter for selection type (TOP, LIMIT, COUNT)
        max_method = arcpy.Parameter(
            displayName="Max Records Method",
            name="max_method",
            datatype="GPString",
            parameterType="Required",  # Required parameter
            direction="Input",
        )

        # Set the allowed values and default
        max_method.filter.type = "ValueList"
        max_method.filter.list = ["TOP", "LIMIT", "COUNT"]
        max_method.value = "COUNT"  # Default value

        max_samples = arcpy.Parameter(
            # category="Advanced",
            name="max_samples",
            displayName="Max FEL Samples",
            direction="Input",
            datatype="GPLong",
            parameterType="Required",
        )
        max_samples.value = self.max_samples

        title_threshold = arcpy.Parameter(
            # category="Advanced",
            name="title_threshold",
            displayName="Title Threshold (0.0-1.0)",
            direction="Input",
            datatype="GPDouble",
            parameterType="Required",
        )
        title_threshold.value = self.title_threshold

        gen_mode = arcpy.Parameter(
            # category="Advanced",
            displayName="Generate",
            name="gen_mode",
            datatype="GPString",
            parameterType="Required",  # Required parameter
            direction="Input",
        )
        gen_mode.filter.type = "ValueList"
        gen_mode.filter.list = ["Full Knowledge Base", "Only Metadata"]
        gen_mode.value = "Full Knowledge Base"  # Default value

        kb_path = arcpy.Parameter(
            name="kb_path",
            displayName="KB Path",
            direction="Input",
            datatype="GPString",
            parameterType="Required",
        )
        curr_proj = arcpy.mp.ArcGISProject("CURRENT")
        kb_path.value = curr_proj.homeFolder

        kb_name = arcpy.Parameter(
            name="kb_name",
            displayName="KB Name",
            direction="Input",
            datatype="GPString",
            parameterType="Required",
        )
        kb_name.value = os.path.basename(os.path.normpath(kb_path.value))

        return [
            include_layer,
            exclude_layer,
            max_method,
            max_records,
            max_values,
            max_samples,
            title_threshold,
            gen_mode,
            kb_path,
            kb_name,
        ]

    def isLicensed(
        self,
    ):
        """Check if the tool is licensed to run.

        Returns
        -------
        bool
            Always returns True as no special license is required.
        """
        return True

    def updateParameters(
        self,
        parameters,
    ):
        """Update parameter values and properties.

        This method is called whenever a parameter has been changed.

        Parameters
        ----------
        parameters : list
            List of parameter objects to update.
        """
        return

    def updateMessages(
        self,
        parameters,
    ):
        """Update tool messages.

        This method is called after internal validation.

        Parameters
        ----------
        parameters : list
            List of parameter objects to validate.
        """
        return

    def _esri_field_type_to_dtype(
        self,
        esri_field_type: str,
    ) -> str:
        """Convert ESRI field type to simplified data type string.

        Parameters
        ----------
        esri_field_type : str
            The ESRI field type (e.g., "esriFieldTypeString").

        Returns
        -------
        str
            Simplified data type string (e.g., "String", "Integer").
        """
        return {
            "esriFieldTypeBigInteger": "BigInteger",
            "esriFieldTypeDate": "Date",
            "esriFieldTypeDateOnly": "Date",
            "esriFieldTypeDouble": "Double",
            "esriFieldTypeGUID": "GUID",
            "esriFieldTypeGeometry": "Geometry",
            "esriFieldTypeGlobalID": "GlobalID",
            "esriFieldTypeInteger": "Integer",
            "esriFieldTypeOID": "OID",
            "esriFieldTypeSingle": "Single",
            "esriFieldTypeSmallInteger": "SmallInteger",
            "esriFieldTypeString": "String",
        }.get(esri_field_type, esri_field_type)

    def _esri_shape_type_to_stype(
        self,
        esri_shape_type: str,
    ) -> str:
        """Convert ESRI shape type to simplified data type string.

        Parameters
        ----------
        esri_shape_type : str
            The ESRI shape type (e.g., "esriGeometryPoint", "esriGeometryPolyline", "esriGeometryPolygon").

        Returns
        -------
        str
            Simplified data type string (e.g., "Point", "Polyline" or "Polygon").
        """
        return {
            "esriGeometryPoint": "Point",
            "esriGeometryPolyline": "Polyline",
            "esriGeometryPolygon": "Polygon",
            "esriGeometryMultipoint": "Multipoint",
        }.get(esri_shape_type, esri_shape_type)

    def _add_domains_to_values(
        self,
        columns: list[Column],
    ) -> None:
        """Add domains to columns values.

        :param columns: List of columns to add domains to.
        :type columns: List[Column]
        """
        for column in columns:
            column.values = list(set(column.values) | set(column.keyval.keys()))
        # TODO - Add Range values !

    def _desc_columns_web(
        self,
        fl,
        layer_name,
    ) -> list[Column]:
        """Describe all columns in a web-based feature layer.

        Parameters
        ----------
        fl : arcgis.features.FeatureLayer
            The feature layer to analyze.
        layer_name : str
            Name of the layer for reference.

        Returns
        -------
        list[Column]
            List of Column objects describing the layer's fields.
        """
        columns = []
        properties = fl.properties
        for field in properties.fields:
            hints = []
            keyval = {}
            minmax = []
            layer_field = f"{layer_name}.{field.name}"
            dtype = self._esri_field_type_to_dtype(field.type)
            if self._add_message:
                arcpy.AddMessage(f"{field.name=} {field.type=} {field.alias=}")
            if dtype.lower() in self.exclude_types:
                continue
            if field.name.lower() in self.exclude_names:
                continue
            if (
                field.name == properties.geometryProperties.shapeLengthFieldName
                if hasattr(properties, "geometryProperties")
                else ""
            ):
                continue
            if (
                field.name == properties.geometryProperties.shapeAreaFieldName
                if hasattr(properties, "geometryProperties")
                else ""
            ):
                continue
            alias = field.alias.replace("_", " ")
            if field.domain and field.domain.type == "codedValue":
                for codedValue in field.domain.codedValues:
                    keyval[str(codedValue.code).strip()] = str(codedValue.name).strip()
                    hints.append(
                        f"Set {field.name} to '{codedValue.code}' for '{codedValue.name}'."
                    )
                    if self._add_message:
                        arcpy.AddMessage(
                            f"  Coded {codedValue.code} = {codedValue.name}"
                        )
            elif field.domain and field.domain.type == "range":
                minmax = field.domain.range
                hints.append(f"Range is from {minmax[0]} to {minmax[1]}")
                if self._add_message:
                    arcpy.AddMessage(f"  Range: {minmax[0]} to {minmax[1]}")

            try:
                if field.description:
                    hints.append(field.description)
            except (AttributeError, KeyError):
                pass

            columns.append(
                Column(
                    name=field.name,
                    alias=alias.lower(),
                    dtype=dtype,
                    minmax=minmax,
                    keyval=keyval,
                    hints=hints,
                )
            )
        return columns

    def _desc_columns(
        self,
        layer_name,
        desc,
        domains: dict[str, arcpy.da.Domain],
    ) -> list[Column]:
        """Describe all columns in a local feature layer.

        Parameters
        ----------
        layer_name : str
            Name of the layer for reference.
        desc : arcpy.Describe
            ArcPy describe object for the layer.
        domains : dict[str, arcpy.da.Domain], optional
            Dictionary of domain objects keyed by domain name.

        Returns
        -------
        list[Column]
            List of Column objects describing the layer's fields.
        """
        columns = []
        for field in desc.fields:
            hints = []
            keyval = {}
            minmax = []
            layer_field = f"{layer_name}.{field.name}"
            arcpy.AddMessage(f"{field.name=} {field.type=} {field.aliasName=}")
            if field.type.lower() in self.exclude_types:
                continue
            if field.name.lower() in self.exclude_names:
                continue
            if field.name == getattr(desc, "lengthFieldName", ""):
                continue
            if field.name == getattr(desc, "areaFieldName", ""):
                continue
            if field.name == getattr(desc, "globalIDFieldName", ""):
                continue
            alias = field.aliasName.replace("_", " ")

            subtype_field = getattr(desc, "subtypeFieldName", "")
            if subtype_field and field.name.lower() == subtype_field.lower():
                subtypes = arcpy.da.ListSubtypes(desc.catalogPath)
                for code, info in subtypes.items():
                    name = info["Name"].title()
                    keyval[str(code)] = name
                    hints.append(f"Set {field.name} to '{code}' for '{name}'.")
                    arcpy.AddMessage(f"  Subtype {code} = {name}")

            if field.domain:
                domain = domains.get(field.domain)
                if domain and domain.domainType == "CodedValue":
                    for code, value in domain.codedValues.items():
                        keyval[str(code).strip()] = str(value).strip()
                        hints.append(f"Set {field.name} to '{code}' for '{value}'.")
                        arcpy.AddMessage(f"  Coded {code} = {value}")
                elif domain and domain.domainType == "Range":
                    minmax = domain.range
                    hints.append(f"Range is from {minmax[0]} to {minmax[1]}")
                    arcpy.AddMessage(f"  Range: {minmax[0]} to {minmax[1]}")

            # if skip:
            #     continue

            columns.append(
                Column(
                    name=field.name,
                    alias=alias.lower(),
                    dtype=field.type,
                    minmax=minmax,
                    keyval=keyval,
                    hints=hints,
                )
            )
        return columns

    def _is_majority_title_case(
        self,
        text_list: list[str],
        column_name: str,
        min_word_length: int = 3,
    ) -> bool:
        """Check if majority of words are in title case format.

        Analyzes if over the specified threshold of words with more than
        min_word_length-1 characters are in title case format across all
        strings in the list.

        Parameters
        ----------
        text_list : list[str]
            List of strings to analyze.
        column_name : str
            Name of the column for logging purposes.
        min_word_length : int, optional
            Minimum word length to consider (default: 3).

        Returns
        -------
        bool
            True if the percentage of title case words exceeds a threshold.
        """
        if not text_list:
            return False

        total_qualifying_words = 0
        title_case_words = 0

        for text in text_list:
            # Extract words using regex (letters only)
            words = re.findall(r"[a-zA-Z]+", text)

            for word in words:
                # Only consider words with more than 2 characters
                if len(word) >= min_word_length:  # min_word_length=3 means > 2 chars
                    total_qualifying_words += 1
                    if word.istitle():
                        title_case_words += 1

        # Avoid division by zero
        if total_qualifying_words == 0:
            return False

        percentage = title_case_words / total_qualifying_words
        arcpy.AddMessage(f"Column {column_name} has {percentage:.2%} title case words.")
        return percentage > self.title_threshold

    def _round(
        self,
        v,
    ):
        """Round floating point values to remove precision artifacts.

        Parameters
        ----------
        v : int or float
            Value to round.

        Returns
        -------
        int or float
            Rounded value or original value if not a non-zero float.
        """
        if isinstance(v, float) and v != 0.0:
            r = v
            for n in range(self._round_range):
                r = round(v, n)
                if abs((v - r) / v) < 1.0e-6:
                    break
            return r
        return v

    def _add_values_hints(
        self,
        columns: List[Column],
        counters: List[Counter],
    ) -> None:
        """ "Add hints to columns.

        :param columns: list of Column.
        :param counters: list of Counters.
        """
        for column, counter in zip(columns, counters):
            # Add the most common values.
            column.values.extend([v for (v, _) in counter.most_common(self.max_values)])
            len_col_val = len(column.values)
            if self._add_message:
                value = "value" if len_col_val == 1 else "values"
                # Note, the usage of the word "random" is intentional to remind the user
                # that the values randomly selected are not necessarily representative.
                arcpy.AddMessage(
                    f"Column {column.name} has {len_col_val} randomly selected {value}."
                )
            if len_col_val == 0:
                continue
            if "Integer" in column.dtype:
                text = column.values[0]
                orig = text
                for k, v in column.keyval.items():
                    orig = k
                    text = v.lower()
                    break
                cast_as = self.type_mapping.get(column.dtype, column.dtype)
                column.hints.append(
                    f"ALWAYS use SQL CAST AS {cast_as} when comparing a value with the column {column.name}."
                )
                column.hints.append(
                    f"For example: given >>{column.alias} is {text}<< becomes >>{column.name} = cast({orig} as "
                    f"{cast_as})<<"
                )
            # Check if all the values are in upper case or in lower case
            elif column.keyval and column.dtype.lower() == "string":
                # If there are coded values, don't use like query
                column.hints.append(
                    f"NEVER use SQL LIKE in the WHERE clause for the values of the column {column.name}."
                )
                for k, v in column.keyval.items():
                    column.hints.append(
                        f"For example: given >>{column.alias} is {v.lower()}<< ALWAYS becomes >>{column.name} = '{k}'<<"
                    )
                    break
            elif all(v.isupper() for v in column.values):
                text = column.values[0]
                column.hints.append(
                    f"Make sure to uppercase the compared values of the column {column.name} in the where clause."
                )
                column.hints.append(
                    # TODO - should we use the upper function on the value ?
                    f"For example: given the value >>{text.lower()}<< becomes >>{text}<<"
                )
            elif all(v.islower() for v in column.values):
                text = column.values[0]
                column.hints.append(
                    f"Make sure to lowercase the compared values of the column {column.name} in the where clause."
                )
                column.hints.append(
                    # TODO - should we use the lower function on the value ?
                    f"For example: given the value >>{text.upper()}<< becomes >>{text}<<"
                )
            elif self._is_majority_title_case(column.values, column.name):
                column.hints.append(
                    f"Make sure to use the SQL LIKE in the WHERE clause for the values of the column {column.name}."
                )
                line = column.values[0]
                text = line.split(" ")[0]
                column.hints.append(
                    f"For example: given >>{text.lower()}<< becomes >>{column.name} LIKE '%{text}%'<<"
                )

    def _desc_values_web(
        self,
        feature_layer,
        layer_name,
        columns,
        def_query: str = "",
    ) -> None:
        """Extract and analyze sample values from a web-based feature layer.

        Parameters
        ----------
        feature_layer : arcgis.features.FeatureLayer
            The feature layer to query.
        layer_name : str
            Name of the layer for logging.
        columns : list[Column]
            List of Column objects to populate with values.
        def_query : str, optional
            Definition query to filter records (default: "").
        """
        arcpy.AddMessage(f"{layer_name=} {def_query=}")
        counters = [Counter() for _ in columns]
        try:
            s_columns = [_.name for _ in columns]
            s_columns_set = set(s_columns)
            result = feature_layer.query(
                where=def_query or "1=1", out_fields=s_columns, return_geometry=False
            )

            # This is a hack! If we try to get LOTS of features, somehow result is a dict instance,
            # not a FeatureSet instance :-(

            get_features_inst = lambda _: _.features
            get_features_dict = lambda _: _["features"]
            get_features = (
                get_features_dict if isinstance(result, dict) else get_features_inst
            )

            get_items_inst = lambda _: _.attributes.items()
            get_items_dict = lambda _: _["attributes"].items()
            get_items = get_items_dict if isinstance(result, dict) else get_items_inst

            n = 0
            for feature in get_features(result):
                if random.random() < 0.5 and n <= self.max_records:
                    n += 1
                    values = [v for c, v in get_items(feature) if c in s_columns_set]
                    for c, v in zip(counters, values):
                        if v is not None:
                            v = self._round(v)
                            key = str(v).strip()
                            if key:
                                c[key] += 1
        except RuntimeError as e:
            arcpy.AddWarning(
                f"Search Error on {layer_name}. Try reducing the number of fields."
            )
        self._add_values_hints(columns, counters)

    def _desc_values(
        self,
        layer,
        layer_name,
        desc,
        columns,
    ) -> None:
        """Extract and analyze sample values from a local feature layer.

        Parameters
        ----------
        layer : arcpy mapping layer
            The layer object to query.
        layer_name : str
            Name of the layer for logging.
        desc : arcpy.Describe
            ArcPy describe object for the layer.
        columns : list[Column]
            List of Column objects to populate with values.
        """
        match self.max_method:
            case "TOP":
                sql_clause = (f"TOP {self.max_records}", "")
            case "LIMIT":
                sql_clause = ("", f"LIMIT {self.max_records}")
            case _:
                sql_clause = ("", "")
        if hasattr(layer, "definitionQuery"):
            if layer.definitionQuery == "":
                max_records = self.max_records * 2
                where_clause = f"{desc.OIDFieldName} < {max_records}"
            else:
                where_clause = layer.definitionQuery
        else:
            where_clause = "1=1"
        arcpy.AddMessage(f"{where_clause=}")
        count = int(arcpy.management.GetCount(layer)[0])
        prob = 2.0 if count < self.max_records // 10 else 0.5
        arcpy.AddMessage(f"{count=} {prob=}")
        counters = [Counter() for _ in columns]
        try:
            s_columns = [_.name for _ in columns] if columns else "*"
            with arcpy.da.SearchCursor(
                layer,
                s_columns,
                where_clause=where_clause,
                sql_clause=sql_clause,
            ) as cursor:
                n = 0
                for r in cursor:
                    if random.random() < prob and n <= self.max_records:
                        n += 1
                        for c, v in zip(counters, r):
                            if v is not None:
                                v = self._round(v)
                                key = str(v).strip()
                                if key:
                                    c[key] += 1

                if n == 0:
                    arcpy.AddWarning(
                        f"No records found in {layer_name}. Check the query definition."
                    )
        except RuntimeError as e:
            arcpy.AddWarning(
                f"Search Error on {layer_name}. Try reducing the number of fields."
            )

        self._add_values_hints(columns, counters)

    def _get_gis_for_data_source(
        self,
        data_source: str,
    ) -> GIS:
        """Get GIS object for a given data source.

        If a service needs authentication, then we are expecting a JSON file with the following structure:
        {
            "https://gisportal.com/server/rest/services/foobar/MapServer": {
                "portal_url": "https://myportal.com/portal",
                "username": "foobar",
                "password": "foobar-secret-password",
            },
            ...
        }
        """
        if self._gis_dict is None:
            gis_cred_path = os.environ.get("GIS_CREDENTIALS_PATH")
            if gis_cred_path:
                gis_cred_path = os.path.realpath(gis_cred_path)
            if gis_cred_path and os.path.isfile(gis_cred_path):
                with open(gis_cred_path, "r") as f:
                    self._gis_dict = json.load(f)
            else:
                arcpy.AddMessage(
                    "Env var GIS_CREDENTIALS_PATH is missing or referenced file is not found."
                    " Created an empty GIS dictionary."
                )
                self._gis_dict = {}
        if data_source not in self._gis_dict:
            arcpy.AddMessage(
                f"No GIS credentials found for {data_source}, returning GIS('home')."
            )
            return GIS("home")
        gis_elem = self._gis_dict[data_source]
        if "gis" not in gis_elem:
            arcpy.AddMessage(f"Creating GIS object for {data_source}.")
            gis_elem["gis"] = GIS(
                gis_elem["portal_url"],
                gis_elem["username"],
                gis_elem["password"],
            )
        return gis_elem["gis"]

    def _desc_layer_web(
        self,
        layer,
        layer_name,
    ) -> None:
        """Process and describe a web-based layer completely.

        Parameters
        ----------
        layer : arcpy mapping layer
            The web layer to process.
        layer_name : str
            Name of the layer.
        """
        arcpy.AddMessage("=" * 60)
        arcpy.AddMessage(f"Processing WebLayer {layer_name}.")
        arcpy.AddMessage("=" * 60)

        cim = layer.getDefinition("V3")
        # desc = arcpy.Describe(layer)

        def_queries = {}
        viz_names = set()
        for sub_layer in cim.subLayers:
            def_queries[sub_layer.name] = sub_layer.definitionExpression
            if sub_layer.visibility:
                viz_names.add(sub_layer.name)

        # if not self._gis:
        #     # TODO - Handle named-users with url, username, password and active = False
        #     # Below GIS("home") works for dedicated or built-in users !
        #     self._gis = GIS("home")
        if self._gis_dict and layer.dataSource in self._gis_dict:
            self._gis = self._gis_dict[layer.dataSource]["gis"]
        else:
            self._gis = self._get_gis_for_data_source(layer.dataSource)
        flc = FeatureLayerCollection(layer.dataSource, self._gis)
        for fl in flc.layers:
            properties = fl.properties
            if properties.name in viz_names:
                arcpy.AddMessage(f"Processing {layer_name} {properties.name}.")
                alias = properties.name
                summary = properties.description
                hints = [summary] if summary else []
                columns = self._desc_columns_web(fl, layer_name)
                if columns:
                    stype = self._esri_shape_type_to_stype(properties.geometryType)
                    if any(cim.featureTable.displayField == _.name for _ in columns):
                        display = properties.displayField
                    else:
                        display = columns[0].name if columns else ""
                    def_query = def_queries.get(properties.name, "1=1")
                    self._desc_values_web(fl, layer_name, columns, def_query)
                    self._add_domains_to_values(columns)
                    self.layers.append(
                        Layer(
                            name=f"{layer_name}/{properties.name}",
                            uri=fl.url,
                            alias=alias.lower().replace("_", " "),
                            stype=stype,
                            display=display,
                            subtype=properties.get("subtypeField", ""),
                            columns=columns,
                            hints=hints,
                        )
                    )
                else:
                    arcpy.AddWarning(
                        f"Skipping {properties.name} because columns do not exist."
                    )

    def _desc_layer(
        self,
        layer,
        layer_name,
    ) -> None:
        """Process and describe a local feature layer completely.

        Parameters
        ----------
        layer : arcpy mapping layer
            The local layer to process.
        layer_name : str
            Name of the layer.
        """
        arcpy.AddMessage("=" * 60)
        arcpy.AddMessage(f"Processing FeatureLayer {layer_name}.")
        arcpy.AddMessage("=" * 60)

        # https://pro.arcgis.com/en/pro-app/latest/arcpy/mapping/python-cim-access.htm
        desc = arcpy.Describe(layer)

        #  domain_path = desc.workspace.catalogPath if hasattr(desc, "workspace") else desc.path
        if hasattr(desc, "path"):  # catalogPath
            try:
                fc_path_parts = desc.path.split(".gdb")
                if len(fc_path_parts) > 1:
                    domains_path = fc_path_parts[0] + ".gdb"
                else:
                    domains_path = desc.path
                arcpy.AddMessage(f"Domains path: {domains_path}")
                list_domains = arcpy.da.ListDomains(domains_path)
            except Exception as e:
                arcpy.AddWarning(f"Cannot list the domains for {desc.path}. {e}")
                list_domains = []
        else:
            list_domains = []
        domains = {domain.name: domain for domain in list_domains}

        columns = self._desc_columns(layer_name, desc, domains)
        if not columns:
            arcpy.AddWarning(f"Skipping {layer_name} because columns do not exist.")
            return

        alias = desc.aliasName if hasattr(desc, "aliasName") else layer_name
        hints = []

        try:
            if hasattr(layer, "metadata") and hasattr(layer.metadata, "summary"):
                summary = layer.metadata.summary
                if summary:
                    summary = summary.strip()
                    hints.append(summary)
        except Exception as e:
            arcpy.AddMessage(f"Cannot get layer.metadata.summary for {layer_name}. {e}")

        metadata = None
        if not hints:
            try:
                metadata = arcpy.metadata.Metadata(desc.catalogPath)
                if metadata.summary:
                    hints.append(metadata.summary)
            except Exception as e:
                arcpy.AddMessage(
                    f"Cannot get arcpy.metadata.Metadata for {layer_name}. {e}"
                )

        if not hints and desc.catalogPath.startswith("http"):
            try:
                url = os.path.dirname(desc.catalogPath) + "/info/metadata"
                resp = requests.get(url)
                resp.raise_for_status()
                root = _safe_fromstring(resp.content)
                for elem in root.findall(".//idPurp"):
                    if elem.text:
                        hints.append(elem.text)
            except Exception as e:
                arcpy.AddMessage(f"Cannot get /info/metadata for {layer_name}. {e}")

        if columns:
            # MGR
            cim = layer.getDefinition("V3")
            if any(cim.featureTable.displayField == _.name for _ in columns):
                display = cim.featureTable.displayField
            else:
                display = columns[0].name if columns else ""

            # get column info
            try:
                if hasattr(desc, "catalogPath") and desc.catalogPath:
                    arcpy.AddMessage(f"Getting column metadata for {desc.catalogPath}.")
                    if metadata is None:
                        metadata = arcpy.metadata.Metadata(desc.catalogPath)
                    column_infos = self.extract_column_info_from_metadata(metadata.xml)
                    for column in columns:
                        if column.name in column_infos and column_infos[
                            column.name
                        ].get("description"):
                            column.hints.append(
                                column_infos[column.name]["description"]
                            )
            except Exception as e:
                arcpy.AddMessage(f"Cannot get column metadata for {layer_name}. {e}")

            self._desc_values(layer, layer_name, desc, columns)
            self._add_domains_to_values(columns)
            self.layers.append(
                Layer(
                    name=layer_name,
                    uri=layer.dataSource,
                    alias=alias.lower().replace("_", " "),
                    stype=desc.shapeType,
                    display=display,
                    subtype=desc.subtypeFieldName,
                    columns=columns,
                    hints=hints,
                )
            )
        else:
            arcpy.AddWarning(f"Skipping {layer_name} because columns do not exist.")

    def extract_column_info_from_metadata(
        self,
        xml_string,
    ) -> dict:
        """Extract column information from XML metadata string.

        Parameters
        ----------
        xml_string : str
            XML metadata string.

        Returns
        -------
        dict: Dictionary containing column information."""

        columns = {}

        try:
            root = _safe_fromstring(xml_string)

            for attr in root.findall(".//attr"):
                column_info = {
                    "name": attr.findtext("attrlabl"),
                    "type": attr.findtext("attrtype"),
                    "description": attr.findtext("attrdef"),
                }
                columns[attr.findtext("attrlabl")] = column_info

        except Exception as e:
            arcpy.AddError(f"Error parsing XML string: {e}")

        return columns

    def _desc_table(
        self,
        table,
        table_name,
    ) -> None:
        """Process and describe a standalone table.

        Parameters
        ----------
        table : arcpy mapping table
            The table object to process.
        table_name : str
            Name of the table.
        """
        arcpy.AddMessage("=" * 60)
        arcpy.AddMessage(f"Processing Table {table_name}.")
        arcpy.AddMessage("=" * 60)

        desc = arcpy.Describe(table)

        if hasattr(desc, "path"):
            try:
                fc_path_parts = desc.path.split(".gdb")
                if len(fc_path_parts) > 1:
                    domains_path = fc_path_parts[0] + ".gdb"
                else:
                    domains_path = desc.path
                arcpy.AddMessage(f"Domains path: {domains_path}")
                list_domains = arcpy.da.ListDomains(domains_path)
            except Exception as e:
                arcpy.AddWarning(f"Cannot list the domains for {desc.path}. {e}")
                list_domains = []
        else:
            list_domains = []
        domains = {domain.name: domain for domain in list_domains}

        columns = self._desc_columns(table_name, desc, domains)
        if not columns:
            arcpy.AddWarning(f"Skipping {table_name} because columns do not exist.")
            return

        alias = desc.aliasName if hasattr(desc, "aliasName") else table_name
        hints = []

        metadata = None
        try:
            metadata = arcpy.metadata.Metadata(desc.catalogPath)
            if metadata.summary:
                hints.append(metadata.summary)
        except Exception as e:
            arcpy.AddMessage(
                f"Cannot get arcpy.metadata.Metadata for {table_name}. {e}"
            )

        display = columns[0].name

        try:
            if hasattr(desc, "catalogPath") and desc.catalogPath:
                arcpy.AddMessage(f"Getting column metadata for {desc.catalogPath}.")
                if metadata is None:
                    metadata = arcpy.metadata.Metadata(desc.catalogPath)
                column_infos = self.extract_column_info_from_metadata(metadata.xml)
                for column in columns:
                    if column.name in column_infos and column_infos[column.name].get(
                        "description"
                    ):
                        column.hints.append(column_infos[column.name]["description"])
        except Exception as e:
            arcpy.AddMessage(f"Cannot get column metadata for {table_name}. {e}")

        self._desc_values(table, table_name, desc, columns)
        self._add_domains_to_values(columns)
        self.layers.append(
            Layer(
                name=table_name,
                uri=table.dataSource,
                alias=alias.lower().replace("_", " "),
                stype="Table",
                display=display,
                subtype=getattr(desc, "subtypeFieldName", ""),
                columns=columns,
                hints=hints,
            )
        )

    def _desc_layer_list(
        self,
        exclude_layers: list[str],
        include_layers: list[str],
    ):
        """Process all layers and tables in the current ArcGIS Pro project.

        Parameters
        ----------
        exclude_layers : list[str]
            List of layer/table names to exclude from processing.
        include_layers : list[str]
            List of layer/table names to include (if empty, all are included).
        """
        self.layers = []

        curr_proj = arcpy.mp.ArcGISProject("CURRENT")
        active_map = curr_proj.activeMap

        # Process feature layers and web layers
        for layer in active_map.listLayers():
            layer_name = layer.longName
            arcpy.SetProgressorLabel(f"Processing {layer_name}...")
            if arcpy.env.isCancelled:
                break

            if should_skip_layer(layer, layer_name, include_layers, exclude_layers):
                continue

            if layer.isFeatureLayer:
                self._desc_layer(layer, layer_name)
            elif layer.isWebLayer:
                self._desc_layer_web(layer, layer_name)

        # Process standalone tables
        for table in active_map.listTables():
            table_name = table.name
            arcpy.SetProgressorLabel(f"Processing {table_name}...")
            if arcpy.env.isCancelled:
                break

            if exclude_layers and table_name in exclude_layers:
                continue
            if include_layers and table_name not in include_layers:
                continue
            if hasattr(table, "isBroken") and table.isBroken:
                continue

            self._desc_table(table, table_name)

    def _execute(
        self,
        parameters,
    ) -> None:
        """Execute the main tool logic with given parameters.

        Parameters
        ----------
        parameters : list
            List of parameter values from the tool interface.
        """
        include_text = parameters[0].valueAsText
        exclude_text = parameters[1].valueAsText

        include_layers = include_text.split(";") if include_text else []
        exclude_layers = exclude_text.split(";") if exclude_text else []
        include_layers = [_.replace("'", "") for _ in include_layers]
        exclude_layers = [_.replace("'", "") for _ in exclude_layers]

        self.max_method = parameters[2].valueAsText
        self.max_records = parameters[3].value
        self.max_values = parameters[4].value
        self.max_samples = parameters[5].value
        self.title_threshold = parameters[6].value
        self._desc_layer_list(exclude_layers, include_layers)

    def execute(
        self,
        parameters,
        _,
    ) -> None:
        arcpy.env.autoCancelling = False
        self._execute(parameters)
        if arcpy.env.isCancelled:
            return

        gen_node = parameters[7].value
        kb_path = parameters[8].valueAsText
        kb_name = parameters[9].valueAsText

        arcpy.SetProgressorLabel("Creating Knowledge Base...")
        arcpy.AddMessage("=" * 60)

        os.makedirs(kb_path, exist_ok=True)

        layers = [layer.prune_columns() for layer in self.layers]
        layers = [layer for layer in layers if layer.has_columns]

        fel_layers = None
        if layers:
            fel_layers = Layers(layers=layers)
            fel_layers.dump(kb_path)
            arcpy.AddMessage(f"Saved Layers.json to {kb_path}.")
        else:
            arcpy.AddWarning("Did not find any feature layers to process :-(")

        if not fel_layers:
            return

        if gen_node == "Only Metadata":
            arcpy.AddWarning("Examples and embeddings were NOT generated!")
            return

        fel = FEL(layers=fel_layers, use_ilike=False)

        # Generate FEL0 data (mix of FEL1 and FEL2 converted to FEL0)
        fel0_items = [
            fel.create_line_1().to_fel0() for _ in range(self.max_samples // 2)
        ]
        fel0_items += [
            fel.create_line_2().to_fel0() for _ in range(self.max_samples // 2)
        ]
        for layer in fel_layers.layers:
            if layer.has_subtype:
                for code, name in layer.code_name_items():
                    fel0_items.append(
                        layer.create_fel_line(code=code, name=name).to_fel0()
                    )
            else:
                fel0_items.append(layer.create_fel_line().to_fel0())
        for layer1, layer2 in zip(fel_layers.layers, fel_layers.layers):
            fel0_items.append(fel.create_line_2(layer1, layer2).to_fel0())

        # Generate FEL1 data
        fel1_items = [fel.create_line_1() for _ in range(self.max_samples)]
        for layer in fel_layers:
            if layer.has_subtype:
                for code, name in layer.code_name_items():
                    fel1_items.append(layer.create_fel_line(code=code, name=name))
            else:
                fel1_items.append(layer.create_fel_line())

        # Generate FEL2 data
        fel2_items = [fel.create_line_2() for _ in range(self.max_samples)]
        for layer1, layer2 in zip(fel_layers.layers, fel_layers.layers):
            fel2_items.append(fel.create_line_2(layer1, layer2))

        # Save FELTextMeta for each level
        all_items = {"FEL0": fel0_items, "FEL1": fel1_items, "FEL2": fel2_items}
        for fel_dir, items in all_items.items():
            fel_text_meta = FELTextMeta(examples=items, fel_dir=fel_dir)
            fel_text_meta.dump(kb_path)
            arcpy.AddMessage(f"Saved {fel_dir} text meta ({len(items)} examples).")

        # Generate and save embeddings
        generate_embeddings(kb_path)

        # Add entry to KBase.json
        try:
            kb_manager = KBManager.load()
            kb_manager.add_entry(kb_name, kb_path)
            arcpy.AddMessage(f"Added '{kb_name}' entry to Knowledge Base Manager.")
        except Exception as e:
            arcpy.AddWarning(f"Could not update Knowledge Base Manager: {e}")

    def postExecute(
        self,
        parameters,
    ):
        """Perform any post-execution cleanup or processing.

        Parameters
        ----------
        parameters : list
            List of parameter values from the tool interface.
        """
        return
