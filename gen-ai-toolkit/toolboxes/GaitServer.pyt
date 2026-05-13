import os
import sys

# https://devtopia.esri.com/ArcGISPro/Python/wiki/Custom-Python-Registry-Keys-and-Environment-Variables
sys.path.insert(
    0,
    os.path.join(
        os.environ["APPDATA"],
        "python",
        f"python{sys.version_info[0]}{sys.version_info[1]}",
        "site-packages",
    ),
)

from arcpy import (
    Parameter,
    AddMessage,
    AddError,
    Extent,
    Polygon,
    SpatialReference,
    Describe,
    ListFields,
    FieldInfo,
    env,
    SetParameter,
    GetInstallInfo,
)

from arcpy.management import (
    Delete,
    MakeFeatureLayer,
    SelectLayerByLocation,
    SelectLayerByAttribute,
)
from arcpy.analysis import Statistics
from arcpy.conversion import FeaturesToJSON
from arcpy.da import SearchCursor

import json
from contextlib import suppress
from datetime import datetime
from functools import lru_cache
import random
import string


from dataclasses import dataclass
from typing import Optional, Tuple, Literal, Dict, Any

# Constants
DEFAULT_WHERE_CLAUSE = "1=1"
NO_FEATURES_FOUND = "No features found that match attribute and extent filter."

# Error messages
ERROR_DEFAULT = "An error occurred. Check the error log for more details."
ERROR_INVALID_JSON = "Invalid JSON request"
ERROR_MISSING_TYPE = "Missing required field: 'type'"
ERROR_MISSING_LAYER1 = "Missing required parameter for FEL: 'layer1'"
ERROR_MISSING_LAYER = "Missing required parameter for summary statistics: 'layer'"
ERROR_MISSING_FIELD_STATS = "Missing required parameter for summary statistics: 'field_statistics'"

# Selection types
SELECTION_NEW = "NEW_SELECTION"
SELECTION_SUBSET = "SUBSET_SELECTION"
SELECTION_SWITCH = "SWITCH_SELECTION"


@dataclass(frozen=True)
class FieldStatistic:
    """Represents a field and its associated statistic.

    :ivar field: The name of the field.
    :ivar statistic: The statistic to compute for the field.
    """

    field: str
    statistic: str


@dataclass(frozen=True)
class GAITRequest:
    """Request object for GAIT operations."""

    # Common parameters
    type: str
    prompt: str
    output: Optional[str] = None  # If geojson, return as geojson; if geojson_file, return file to download
    fields: Optional[str] = None
    extent: Optional[str] = None
    # FEL parameters
    layer1: Optional[str] = None
    where1: Optional[str] = None
    layer2: Optional[str] = None
    where2: Optional[str] = None
    relation: Optional[str] = None
    distance: Optional[float] = None
    unit: Optional[str] = None
    max_count: Optional[int] = None
    batch_size: Optional[int] = None
    # Summarized statistics parameters
    field_statistics: Optional[Tuple[FieldStatistic]] = None
    case_field: Optional[Tuple[str]] = None
    layer: Optional[str] = None
    where: Optional[str] = None

    def __init__(self, **kwargs):
        object.__setattr__(self, "type", kwargs.get("type"))
        object.__setattr__(self, "prompt", kwargs.get("prompt"))
        object.__setattr__(self, "output", kwargs.get("output"))
        object.__setattr__(self, "fields", kwargs.get("fields"))
        extent_value = kwargs.get("extent")
        if extent_value is not None:
            object.__setattr__(
                self, "extent", json.dumps(extent_value) if isinstance(extent_value, dict) else str(extent_value)
            )
        else:
            object.__setattr__(self, "extent", None)
        object.__setattr__(self, "layer1", kwargs.get("layer1"))
        object.__setattr__(self, "where1", kwargs.get("where1"))
        object.__setattr__(self, "layer2", kwargs.get("layer2"))
        object.__setattr__(self, "where2", kwargs.get("where2"))
        object.__setattr__(self, "relation", kwargs.get("relation"))
        object.__setattr__(self, "distance", kwargs.get("distance"))
        object.__setattr__(self, "unit", kwargs.get("unit"))
        object.__setattr__(self, "max_count", kwargs.get("max_count"))
        object.__setattr__(self, "batch_size", kwargs.get("batch_size"))
        fs_list = kwargs.get("field_statistics")
        if fs_list is not None:
            fs_tuple = tuple(FieldStatistic(**fs) for fs in fs_list)
            object.__setattr__(self, "field_statistics", fs_tuple)
        else:
            object.__setattr__(self, "field_statistics", None)
        case_field_list = kwargs.get("case_field")
        if case_field_list is not None:
            case_field_tuple = tuple(case_field_list)
            object.__setattr__(self, "case_field", case_field_tuple)
        else:
            object.__setattr__(self, "case_field", None)
        object.__setattr__(self, "layer", kwargs.get("layer"))
        object.__setattr__(self, "where", kwargs.get("where"))


@dataclass
class GAITResponse:
    """Response object for GAIT operations."""

    geojson: Optional[Dict[str, Any]] = None
    layer_filter: Optional[str] = None
    batch_queries: Optional[list[str]] = None
    overall_time: Optional[str] = None
    count: Optional[int] = None
    head: Optional[list[str]] = None
    body: Optional[list[tuple]] = None
    message: str = ""
    warn: Optional[str] = None
    error: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert response to dictionary, excluding None values and serializing datetime objects recursively."""

        def serialize_value(value):
            """Recursively serialize values, converting datetime objects to ISO format."""
            if value is None:
                return None
            elif isinstance(value, datetime):
                return value.isoformat()
            elif isinstance(value, (list, tuple)):
                return [serialize_value(item) for item in value]
            elif isinstance(value, dict):
                return {k: serialize_value(v) for k, v in value.items()}
            else:
                return value

        result = {}
        keys = self.__dataclass_fields__.keys()
        for key, value in vars(self).items():
            if value is not None and key in keys:
                result[key] = serialize_value(value)
        return result


class Toolbox(object):
    def __init__(self):
        self.label = "GaitServerToolbox"
        self.alias = "GaitServerToolbox"
        self.tools = [
            GaitServerTool,
        ]


class BaseTool(object):
    def __init__(self):
        self.canRunInBackground = True

    def getParameterInfo(self):
        return []

    def isLicensed(self):
        return True

    def updateParameters(self, parameters):
        return

    def updateMessages(self, parameters):
        return

    def execute(self, parameters, messages):
        return


class GaitServerTool(BaseTool):
    def __init__(self):
        super().__init__()
        self.label = "GAIT Server Tool"
        self.description = """
        Takes a GAITRequest object and returns a GAITResponse object with relevant information.
        """

    def getParameterInfo(self):
        out_response = Parameter(
            name="Response",
            displayName="Response",
            direction="Output",
            datatype="GPString",
            parameterType="Derived",
        )

        out_file = Parameter(
            name="geojson_file",
            displayName="GeoJSON File",
            direction="Output",
            datatype="DEFile",
            parameterType="Derived",
        )

        in_request = Parameter(
            name="Request",
            displayName="Request",
            direction="Input",
            datatype="GPString",
            parameterType="Required",
        )

        return [
            out_response,
            out_file,
            in_request,
        ]

    def execute(self, parameters, messages):
        out_response = GAITResponse()
        start = datetime.now()
        try:
            # Parse JSON request with error handling
            request_json = parameters[2].valueAsText or "{}"
            if not request_json.strip():
                request_json = "{}"
            request = GAITRequest(**json.loads(request_json))

            # Validate required fields
            if not hasattr(request, "type") or not request.type:
                out_response.error = ERROR_MISSING_TYPE
                out_response.message = ERROR_DEFAULT
                AddError(out_response.error)
                out_response.overall_time = _get_time_elapsed(start)
                parameters[0].value = json.dumps(out_response.to_dict(), ensure_ascii=False)
                return

        except (json.JSONDecodeError, TypeError) as e:
            out_response.error = f"{ERROR_INVALID_JSON}: {e}"
            out_response.message = ERROR_DEFAULT
            AddError(out_response.error)
            out_response.overall_time = _get_time_elapsed(start)
            parameters[0].value = json.dumps(out_response.to_dict(), ensure_ascii=False)
            return
        except Exception as e:
            out_response.error = f"Error parsing request: {e}"
            out_response.message = ERROR_DEFAULT
            AddError(out_response.error)
            out_response.overall_time = _get_time_elapsed(start)
            parameters[0].value = json.dumps(out_response.to_dict(), ensure_ascii=False)
            return

        match request.type:
            case "fel":
                # Validate FEL required parameters
                if not request.layer1:
                    out_response.error = ERROR_MISSING_LAYER1
                    out_response.message = ERROR_DEFAULT
                    AddError(out_response.error)
                    parameters[0].value = json.dumps(out_response.to_dict(), ensure_ascii=False)
                    return

                out_response = _get_fel_response(
                    request.layer1,
                    request.where1 or DEFAULT_WHERE_CLAUSE,
                    request.layer2,
                    request.where2 or DEFAULT_WHERE_CLAUSE,
                    request.relation,
                    request.distance,
                    request.unit,
                    request.extent,
                    request.output,
                    request.fields,
                    request.max_count or sys.maxsize,
                    min(
                        (request.batch_size or sys.maxsize),
                        (request.max_count or sys.maxsize),
                    ),
                )

                if request.output == "geojson_file" and hasattr(out_response, "temp_geojson"):
                    try:
                        _write_geojson(out_response.temp_geojson)
                    except (TypeError, ValueError) as e:
                        out_response.error = f"Error: Data is not JSON serializable. Details: {e}"
                        out_response.message = ERROR_DEFAULT
                        AddError(out_response.error)
                    except FileNotFoundError:
                        out_response.error = "Error: The directory does not exist and could not be created."
                        out_response.message = ERROR_DEFAULT
                        AddError(out_response.error)
                    except PermissionError:
                        out_response.error = "Error: Permission denied when writing geojson file."
                        out_response.message = ERROR_DEFAULT
                        AddError(out_response.error)
                    except OSError as e:
                        out_response.error = f"OS error occurred: {e}"
                        out_response.message = ERROR_DEFAULT
                        AddError(out_response.error)
                    except Exception as e:
                        out_response.error = f"Unexpected error: {e}"
                        out_response.message = ERROR_DEFAULT
                        AddError(out_response.error)

            case "summ_stat":
                # Validate summary statistics required parameters
                if not request.layer:
                    out_response.error = ERROR_MISSING_LAYER
                    out_response.message = ERROR_DEFAULT
                    AddError(out_response.error)
                    parameters[0].value = json.dumps(out_response.to_dict(), ensure_ascii=False)
                    return
                if not request.field_statistics:
                    out_response.error = ERROR_MISSING_FIELD_STATS
                    out_response.message = ERROR_DEFAULT
                    AddError(out_response.error)
                    parameters[0].value = json.dumps(out_response.to_dict(), ensure_ascii=False)
                    return

                out_response = _get_summ_stat_response(
                    request.layer,
                    request.where or DEFAULT_WHERE_CLAUSE,
                    request.field_statistics,
                    request.case_field,
                    request.extent,
                    request.max_count or sys.maxsize,
                    min(
                        (request.batch_size or sys.maxsize),
                        (request.max_count or sys.maxsize),
                    ),
                )

            case _:
                out_response.warn = f"Unrecognized request type '{request.type}'. Supported types: 'fel', 'summ_stat'."

        out_response.overall_time = _get_time_elapsed(start)
        parameters[0].value = json.dumps(out_response.to_dict(), ensure_ascii=False)


def _generate_small_uuid(
    length: int = 8,
) -> str:
    """Generate a small UUID-like string of specified length.

    :param length: The length of the UUID-like string.
    :return: A string containing random hex characters in lower case.
    """
    # Create hex string from random choices
    return "".join(random.choices(string.hexdigits.lower(), k=length))


def _get_dbms_statistic(statistic: str) -> str:
    """Convert statistic string to DBMS statistic parameter."""
    match statistic.lower():
        case "sum":
            return "DBMS_SUM"
        case "mean":
            return "DBMS_MEAN"
        case "min":
            return "DBMS_MIN"
        case "max":
            return "DBMS_MAX"
        case "std":
            return "DBMS_STD"
        case "count":
            return "DBMS_COUNT"
        case "median":
            return "DBMS_MEDIAN"
        case "variance":
            return "DBMS_VARIANCE"
        case _:
            return statistic


def _get_overlap_type(
    relation: str,
) -> Tuple[
    Literal["INVERT", "NOT_INVERT"] | None,
    Literal[
        "INTERSECT",
        "INTERSECT_3D",
        "INTERSECT_DBMS",
        "WITHIN_A_DISTANCE_GEODESIC",
        "WITHIN_A_DISTANCE",
        "WITHIN_A_DISTANCE_3D",
        "CONTAINS",
        "COMPLETELY_CONTAINS",
        "CONTAINS_CLEMENTINI",
        "WITHIN",
        "COMPLETELY_WITHIN",
        "WITHIN_CLEMENTINI",
        "ARE_IDENTICAL_TO",
        "BOUNDARY_TOUCHES",
        "SHARE_A_LINE_SEGMENT_WITH",
        "CROSSED_BY_THE_OUTLINE_OF",
        "HAVE_THEIR_CENTER_IN",
    ]
    | None,
]:
    """Convert relation string to ArcPy spatial relationship parameters.

    :param relation: The spatial relationship string
    :return: Tuple of (invert_flag, overlap_type)
    """
    if not relation:
        return "NOT_INVERT", "INTERSECT"

    match relation.lower():
        case "intersects":
            return "NOT_INVERT", "INTERSECT"
        case "notintersects":
            return "INVERT", "INTERSECT"
        case "withindistance":
            return "NOT_INVERT", "WITHIN_A_DISTANCE"
        case "notwithindistance":
            return "INVERT", "WITHIN_A_DISTANCE"
        case "contains":
            return "NOT_INVERT", "CONTAINS"
        case "notcontains":
            return "INVERT", "CONTAINS"
        case "within":
            return "NOT_INVERT", "WITHIN"
        case "notwithin":
            return "INVERT", "WITHIN"
        case _:
            return "NOT_INVERT", "INTERSECT"


def _translate_units(units: str) -> str:
    """Translate unit abbreviations to ArcPy distance unit names.

    :param units: Unit abbreviation string
    :return: Full unit name for ArcPy
    """
    if not units:
        return "Meters"  # Default unit

    match units.lower():
        case "km":
            return "Kilometers"
        case "m":
            return "Meters"
        case "mi":
            return "Miles"
        case "ft":
            return "Feet"
        case "yd":
            return "Yards"
        case "nmi":
            return "Nautical Miles"
        case "in":
            return "Inches"
        case _:
            return units.capitalize()


def _get_search_distance(distance: float, units: str) -> str:
    """Format distance and units for ArcPy spatial operations.

    :param distance: Distance value
    :param units: Unit string
    :return: Formatted distance string or empty string
    """
    if distance is None or distance <= 0:
        return ""
    return f"{distance} {_translate_units(units)}"


def _get_time_elapsed(start_time: datetime) -> str:
    td = datetime.now() - start_time
    s = td.seconds
    mcs = td.microseconds
    # Calculate hours, minutes, and remaining seconds
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    # Calculate milliseconds from microseconds
    ms = mcs // 1000
    return f"{h:02}:{m:02}:{s:02}.{ms:02}"


def _get_batch_queries(
    layer: str, max_count: int, batch_size: int, fids: list[int] | None = None
) -> Tuple[str, list[str], int, str]:
    """
    Inputs:
    - layer: The name of the feature layer to get batch queries for.
    - max_count: The maximum number of FIDs to process.
    - batch_size: The maximum number of FIDs per batch query.
    - fids: Optional list of FIDs to use. If None, all FIDs from the layer will be used.
    Returns a tuple of:
    - The WHERE clause for the layer
    - List of SQL statements chunking FIDs into groups of batch_size
    - Total count of FIDs
    - Message indicating number of features found
    """
    # Input validation
    if max_count <= 0:
        max_count = sys.maxsize
    if batch_size <= 0:
        batch_size = sys.maxsize

    desc = Describe(layer)
    oid_field = desc.OIDFieldName
    out_msg = ""
    layer_clause = "1=-1"
    sql_statements = []

    if fids is None:
        fidset = desc.FIDSet
        fids = [] if fidset == "" else sorted([int(fid) for fid in fidset.split(";")])
    total_count = len(fids)

    if total_count == 0:
        out_msg = NO_FEATURES_FOUND
    else:
        if total_count > max_count:
            fids = fids[:max_count]
            out_msg = f"Feature count ({total_count:,}) exceeds maximum allowed ({max_count:,}). Returning first {max_count:,} features."
            total_count = max_count
        else:
            out_msg = f"Found {total_count:,} features."

        layer_clause = f"{oid_field} IN ({','.join(map(str, fids))})"
        # Chunk FIDs into groups of batch_size
        for i in range(0, total_count, batch_size):
            chunk = fids[i : i + batch_size]
            sql = f"{oid_field} IN ({','.join(map(str, chunk))})"
            sql_statements.append(sql)

    return (layer_clause, sql_statements, total_count, out_msg)


def _get_extent(extent_str: str) -> Extent | None:
    """Parse extent string into Extent object safely.

    :param extent_str: JSON string or space-separated extent values
    :return: Extent object or None if parsing fails
    """
    if not extent_str:
        return None

    try:
        dict_extent = json.loads(extent_str)
        sr = SpatialReference(dict_extent["spatialReference"]["wkid"])
        return Extent(
            dict_extent["xmin"],
            dict_extent["ymin"],
            dict_extent["xmax"],
            dict_extent["ymax"],
            spatial_reference=sr,
        )
    except Exception:
        try:
            # Fallback to space-separated string parsing
            xmin, ymin, xmax, ymax, sr_str = extent_str.split(" ")
            sr = SpatialReference()
            sr.loadFromString(sr_str)
            return Extent(float(xmin), float(ymin), float(xmax), float(ymax), spatial_reference=sr)
        except Exception:
            return None


def _select_by_location(
    target_layer: str,
    search_layer: str | Polygon,
    relation: str = "intersects",
    distance: float = 0.0,
    unit: str = "Meters",
    selection_type: (
        Literal[
            "NEW_SELECTION",
            "ADD_TO_SELECTION",
            "REMOVE_FROM_SELECTION",
            "SUBSET_SELECTION",
            "SWITCH_SELECTION",
        ]
        | None
    ) = SELECTION_NEW,
) -> None:
    """Perform spatial selection with error handling.

    :param target_layer: Target layer for selection
    :param search_layer: Search layer or polygon geometry
    :param relation: Spatial relationship
    :param distance: Search distance
    :param unit: Distance unit
    :param selection_type: Selection type
    """
    try:
        invert, overlap_type = _get_overlap_type(relation)
        search_distance = _get_search_distance(distance, unit)
        SelectLayerByLocation(
            target_layer,
            overlap_type,
            search_layer,
            search_distance,
            selection_type,
            invert,
        )
    except Exception as e:
        AddError(f"Spatial selection failed: {e}")
        raise


def _get_field_info(layer: str, fields: str | None) -> FieldInfo | None:
    if not fields:
        return None
    field_list = [x.lower().strip() for x in fields.split(",")]
    field_info = FieldInfo()
    for fld in ListFields(layer):
        if fld.name.lower() in field_list:
            field_info.addField(fld.name, fld.name, "VISIBLE", "NONE")
        else:
            field_info.addField(fld.name, fld.name, "HIDDEN", "NONE")

    return field_info


def _write_geojson(geojson: Dict[str, Any]) -> None:
    out_path = os.path.join(env.scratchFolder, "features.geojson")
    if not os.path.isfile(out_path):
        with open(out_path, "x", encoding="utf-8") as f:
            json.dump(geojson, f, ensure_ascii=False)
    SetParameter(1, out_path)


@lru_cache(None)
def _get_fel_response(
    layer1: str,
    where1: str,
    layer2: str,
    where2: str,
    relation: str,
    distance: float,
    unit: str,
    extent: str,
    output: str,
    fields: str,
    max_count: int = sys.maxsize,
    batch_size: int = sys.maxsize,
) -> GAITResponse:
    """Get Feature Existing Locations response with input validation.

    :param layer1: Primary layer for spatial operations
    :param where1: Where clause for layer1
    :param layer2: Optional secondary layer for spatial operations
    :param where2: Where clause for layer2
    :param relation: Spatial relationship type
    :param distance: Search distance for spatial operations
    :param unit: Distance unit
    :param extent: Extent string for spatial filtering
    :param output: Output mode: 'geojson' to return GeoJSON, 'geojson_file' to write GeoJSON to a file and return its path, any other/unknown value returns queries.
    :param fields: fields to include in output
    :param max_count: Maximum number of features to process
    :param batch_size: Size of feature batches
    :return: GAITResponse object with results
    """
    resp = GAITResponse()
    lhs = None
    rhs = None

    try:
        # Set extent
        bbox = _get_extent(extent)
        lhs = "lhs" + _generate_small_uuid()
        field_info = _get_field_info(layer1, fields)
        MakeFeatureLayer(layer1, lhs, where1, field_info=field_info)
        final_selection_type = SELECTION_SWITCH

        if bbox:
            AddMessage(f"Selecting features from {layer1} that intersect extent...")
            _select_by_location(lhs, bbox.polygon)
            final_selection_type = SELECTION_SUBSET

        if layer2 and relation:
            # FEL2 - Two layer spatial operation
            rhs = "rhs" + _generate_small_uuid()
            MakeFeatureLayer(layer2, rhs, where2)
            if bbox:
                AddMessage(f"Selecting features from {layer2} that intersect extent...")
                _select_by_location(rhs, bbox.polygon)
                final_selection_type = SELECTION_SUBSET
            else:
                final_selection_type = SELECTION_NEW
            _select_by_location(lhs, rhs, relation, distance, unit, final_selection_type)
        elif final_selection_type == SELECTION_SWITCH:
            # Need to select all to get FIDSet for batch_queries
            SelectLayerByAttribute(lhs, final_selection_type)

        if output in ("geojson", "geojson_file"):
            out_path = os.path.join(env.scratchFolder, "features.geojson")
            FeaturesToJSON(lhs, out_path, geoJSON="GEOJSON", outputToWGS84="WGS84")
            with open(out_path, "r", encoding="utf-8") as f:
                if output == "geojson":
                    resp.geojson = json.load(f)
                    resp.message = "Features returned as geojson."
                else:
                    resp.temp_geojson = json.load(f)
                    resp.message = "Writing geojson to file."
        else:
            resp.layer_filter, resp.batch_queries, resp.count, resp.message = _get_batch_queries(
                lhs, max_count, batch_size
            )

            if resp.count <= max_count and final_selection_type == SELECTION_SWITCH:
                # Reset the layer clause to original where1 since
                # it produced less than max_count records and there wasn't a select by location operation.
                resp.layer_filter = where1

    except Exception as e:
        resp.error = f"Find Existing Locations failed: {e}"
        resp.message = ERROR_DEFAULT
        AddError(resp.error)
        resp.count = -1
    finally:
        # Clean up temporary layers
        with suppress(Exception):
            if lhs:
                Delete(lhs)
        with suppress(Exception):
            if rhs:
                Delete(rhs)
    return resp


@lru_cache(None)
def _get_summ_stat_response(
    layer: str,
    where: str,
    field_statistics: Tuple[FieldStatistic],
    case_field: Tuple[str],
    extent: str,
    max_count: int = sys.maxsize,
    batch_size: int = sys.maxsize,
) -> GAITResponse:
    """Get summary statistics response with input validation.

    :param layer: Input layer for statistics
    :param where: Where clause for filtering
    :param field_statistics: Fields and statistics to calculate
    :param case_field: Case fields for grouping
    :param extent: Extent string for spatial filtering
    :param max_count: Maximum number of features to process
    :param batch_size: Size of feature batches. Not currently used.
    :return: GAITResponse object with results
    """
    resp = GAITResponse()

    out_layer = None
    out_table = None

    try:
        # Perform summary statistics query
        out_layer = "out" + _generate_small_uuid()
        MakeFeatureLayer(layer, out_layer, where)
        bbox = _get_extent(extent)
        if bbox:
            # Select by extent
            AddMessage(f"Selecting features that intersect extent...")
            _select_by_location(out_layer, bbox.polygon)

        statistics_fields = [[fs.field, fs.statistic] for fs in field_statistics]
        d = GetInstallInfo()
        version = tuple(int(x) for x in d["Version"].split("."))
        can_use_dbms = (d["ProductName"] == "ArcGISPro" and version >= (3, 4)) or (
            d["ProductName"] == "Server" and version >= (11, 4)
        )
        if can_use_dbms:
            for fs in field_statistics:
                if fs.statistic.upper() in [
                    "RANGE",
                    "FIRST",
                    "LAST",
                    "UNIQUE",
                    "CONCATENATE",
                    "MODE",
                ]:
                    can_use_dbms = False
                    break

            if can_use_dbms:
                for fs in statistics_fields:
                    fs[1] = _get_dbms_statistic(fs[1])

        out_table = os.path.join("memory", "out" + _generate_small_uuid())

        Statistics(
            in_table=out_layer,
            out_table=out_table,
            statistics_fields=statistics_fields,
            case_field=case_field,
            concatenation_separator=":",
        )

        desc = Describe(out_table)
        oid_field = desc.OIDFieldName
        fields = [f.name for f in ListFields(out_table) if f.name != oid_field]
        body = []

        with SearchCursor(out_table, fields) as cursor:
            body = [row for row in cursor]

        if len(body) > max_count:
            resp.message = f"The record count ({len(body):,}) of the requested statistics exceeds maximum allowed ({max_count:,}). Returning first {max_count:,} rows."
            body = body[:max_count]
            resp.warn = resp.message
        else:
            resp.message = f"Calculated {len(body)} row(s)"

        resp.head = [col.replace("dbms_", "") for col in fields]
        resp.body = body

    except Exception as e:
        resp.error = f"Querying for summary statistics failed: {e}"
        resp.message = ERROR_DEFAULT
        AddError(resp.error)
    finally:
        # Clean up resources
        with suppress(Exception):
            if out_table:
                Delete(out_table)
        with suppress(Exception):
            if out_layer:
                Delete(out_layer)
    return resp
