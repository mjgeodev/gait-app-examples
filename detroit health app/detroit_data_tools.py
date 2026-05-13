"""
Detroit Health Data Tools.

ArcGIS FeatureServer helpers and source-specific tool wrappers for Detroit
public health and related policy datasets.
"""

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from copy import deepcopy


_ALLOWED_HOSTS = {"services2.arcgis.com"}
_MAX_LIMIT = 1000
_MAX_TRACE_ROWS = 40


DATASET_REGISTRY = {
    "air_quality": {
        "name": "Air Quality Station Readings",
        "service_url": "https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/bseed_air_quality_station_readings/FeatureServer",
        "default_layer": 1,
        "description": "Air monitor readings and related station observations.",
    },
    "medically_underserved": {
        "name": "Medically Underserved Areas Population",
        "service_url": "https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Medically_Underserved_Areas_Population/FeatureServer/0",
        "default_layer": None,
        "description": "Population and designation context for medically underserved areas.",
    },
    "hospitalizations": {
        "name": "Leading Diagnoses for Hospitalizations",
        "service_url": "https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Number_and_Rate_of_Leading_Diagnoses_for_Hospitalizations/FeatureServer/0",
        "default_layer": None,
        "description": "Counts, rates, and burden indicators for leading hospitalization diagnoses.",
    },
    "school_health_centers": {
        "name": "School Based Health Centers",
        "service_url": "https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/School_Based_Health_Centers/FeatureServer/0",
        "default_layer": None,
        "description": "Locations and attributes of school-based health center access points.",
    },
    "federally_qualified_health_centers": {
        "name": "Federally Qualified Health Centers",
        "service_url": "https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Federally_Qualified_Health_Centers/FeatureServer/0",
        "default_layer": None,
        "description": "FQHC coverage and service access attributes.",
    },
    "school_water_testing": {
        "name": "Charter and Private Schools Water Testing Results",
        "service_url": "https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Charter_and_EEA_Schools_Water_Testing_Results/FeatureServer/0",
        "default_layer": None,
        "description": "School water testing status and follow-up remediation attributes.",
    },
    "communicable_disease": {
        "name": "Confirmed Communicable Disease by Quarter",
        "service_url": "https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Confirmed_Communicable_Disease_Data_by_Quarter_for_Detroit/FeatureServer/0",
        "default_layer": None,
        "description": "Disease counts by quarter and trend indicators.",
    },
    "school_locations": {
        "name": "Primary and Secondary Schools",
        "service_url": "https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Primary_and_Secondary_Schools/FeatureServer/0",
        "default_layer": None,
        "description": "Locations, types, grade levels, and status of primary and secondary schools in Detroit.",
    },
}


_SOURCE_TRACE = []


def begin_trace_turn():
    """Reset per-turn source trace entries before each agent turn."""
    global _SOURCE_TRACE
    _SOURCE_TRACE = []


def get_trace_turn_summary():
    """Return source usage trace for the most recent turn."""
    return deepcopy(_SOURCE_TRACE)


def _record_trace(dataset_id, status, where, out_fields, count, notes=""):
    meta = DATASET_REGISTRY.get(dataset_id, {})
    _SOURCE_TRACE.append(
        {
            "dataset_id": dataset_id,
            "dataset_name": meta.get("name", dataset_id),
            "source_url": meta.get("service_url", ""),
            "status": status,
            "where": where,
            "out_fields": out_fields,
            "record_count": count,
            "notes": notes,
        }
    )
    if len(_SOURCE_TRACE) > _MAX_TRACE_ROWS:
        del _SOURCE_TRACE[:-_MAX_TRACE_ROWS]


def _validate_service_url(service_url):
    parsed = urllib.parse.urlparse(service_url)
    if parsed.hostname not in _ALLOWED_HOSTS:
        raise ValueError(
            "URL host '%s' is not allowed. Allowed: %s"
            % (parsed.hostname, sorted(_ALLOWED_HOSTS))
        )
    return service_url.rstrip("/")


def _resolve_query_url(service_url, default_layer=None):
    base = _validate_service_url(service_url)
    parsed = urllib.parse.urlparse(base)
    path = parsed.path.rstrip("/")

    if re.search(r"/FeatureServer/\d+$", path, flags=re.IGNORECASE):
        query_path = path + "/query"
        return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, query_path, "", "", ""))

    if re.search(r"/FeatureServer$", path, flags=re.IGNORECASE):
        layer_id = 0 if default_layer is None else int(default_layer)
        query_path = "%s/%d/query" % (path, layer_id)
        return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, query_path, "", "", ""))

    raise ValueError("Unsupported ArcGIS service URL pattern: %s" % service_url)


def _http_get_json(url, timeout=25):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "DetroitHealthPolicyCopilot/1.0"},
    )
    last_error = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
            time.sleep(0.5 * (attempt + 1))
        except urllib.error.URLError as exc:
            last_error = exc
            if attempt == 2:
                raise
            time.sleep(0.5 * (attempt + 1))

    if last_error is not None:
        raise last_error
    raise RuntimeError("Request failed unexpectedly.")


def _normalize_query_args(where, out_fields, limit, order_by, include_geometry):
    where_value = (where or "1=1").strip() or "1=1"
    out_fields_value = (out_fields or "*").strip() or "*"
    order_value = (order_by or "").strip()
    include_geometry_value = bool(include_geometry)

    try:
        limit_value = int(limit)
    except (TypeError, ValueError):
        limit_value = 50

    if limit_value < 1:
        limit_value = 1
    if limit_value > _MAX_LIMIT:
        limit_value = _MAX_LIMIT

    return where_value, out_fields_value, limit_value, order_value, include_geometry_value


def _query_dataset(
    dataset_id,
    where="1=1",
    out_fields="*",
    limit=50,
    order_by="",
    include_geometry=False,
):
    if dataset_id not in DATASET_REGISTRY:
        known = ", ".join(sorted(DATASET_REGISTRY.keys()))
        return json.dumps({"error": "Unknown dataset_id", "dataset_id": dataset_id, "known": known})

    meta = DATASET_REGISTRY[dataset_id]
    query_url = _resolve_query_url(meta["service_url"], meta.get("default_layer"))

    where, out_fields, limit, order_by, include_geometry = _normalize_query_args(
        where,
        out_fields,
        limit,
        order_by,
        include_geometry,
    )

    records = []
    fields = []
    warnings = []
    fallback_notes = []
    fallback_attempted = False
    exceeded_transfer = False
    offset = 0
    page_size = min(1000, _MAX_LIMIT)

    try:
        while len(records) < limit:
            fetch_size = min(page_size, max(1, limit - len(records)))
            params = {
                "f": "json",
                "where": where,
                "outFields": out_fields,
                "returnGeometry": "true" if include_geometry else "false",
                "resultRecordCount": str(fetch_size),
                "resultOffset": str(offset),
            }
            if order_by:
                params["orderByFields"] = order_by

            request_url = query_url + "?" + urllib.parse.urlencode(params)
            payload = _http_get_json(request_url)

            if payload.get("error"):
                err_message = payload["error"].get("message", "ArcGIS service error")
                err_details = payload["error"].get("details", [])
                err_text = (err_message + " " + " ".join(err_details)).lower()

                # Auto-fallback on bad LLM field guesses so tool calls remain productive.
                retried = False
                can_safely_fallback = (
                    not fallback_attempted
                    and (
                        "invalid field" in err_text
                        or "invalid query parameters" in err_text
                        or "unable to perform query" in err_text
                    )
                    and (where != "1=1" or out_fields != "*" or bool(order_by))
                )

                if can_safely_fallback:
                    if where != "1=1":
                        fallback_notes.append(
                            "Invalid field in WHERE filter; retried with where=1=1."
                        )
                        where = "1=1"
                        retried = True
                    if out_fields != "*":
                        fallback_notes.append(
                            "Invalid or unsupported out_fields; retried with out_fields=*."
                        )
                        out_fields = "*"
                        retried = True
                    if order_by:
                        fallback_notes.append(
                            "Invalid or unsupported order_by; retried with no ordering."
                        )
                        order_by = ""
                        retried = True

                if retried:
                    fallback_attempted = True
                    records = []
                    fields = []
                    exceeded_transfer = False
                    offset = 0
                    continue

                _record_trace(
                    dataset_id=dataset_id,
                    status="error",
                    where=where,
                    out_fields=out_fields,
                    count=0,
                    notes=err_message,
                )
                return json.dumps(
                    {
                        "error": err_message,
                        "details": err_details,
                        "dataset_id": dataset_id,
                        "dataset_name": meta["name"],
                        "query_url": request_url,
                    },
                    indent=2,
                )

            if not fields:
                fields = payload.get("fields", [])

            features = payload.get("features", [])
            for feat in features:
                row = {"attributes": feat.get("attributes", {})}
                if include_geometry:
                    row["geometry"] = feat.get("geometry")
                records.append(row)

            exceeded_transfer = bool(payload.get("exceededTransferLimit"))
            if not exceeded_transfer or not features:
                break

            offset += len(features)

        if exceeded_transfer and len(records) >= limit:
            warnings.append("Results truncated to requested limit.")
        if limit >= _MAX_LIMIT:
            warnings.append("Result limit capped at %d rows for safety." % _MAX_LIMIT)
        warnings.extend(fallback_notes)

        _record_trace(
            dataset_id=dataset_id,
            status="success" if records else "no_data",
            where=where,
            out_fields=out_fields,
            count=len(records),
            notes="; ".join(fallback_notes),
        )

        return json.dumps(
            {
                "dataset_id": dataset_id,
                "dataset_name": meta["name"],
                "description": meta["description"],
                "source_url": meta["service_url"],
                "query_url": query_url,
                "query_details": {
                    "where": where,
                    "out_fields": out_fields,
                    "order_by": order_by,
                    "limit": limit,
                    "include_geometry": include_geometry,
                },
                "record_count": len(records),
                "records": records,
                "field_info": [
                    {
                        "name": f.get("name", ""),
                        "alias": f.get("alias", f.get("name", "")),
                        "type": f.get("type", ""),
                    }
                    for f in fields
                ],
                "warnings": warnings,
            },
            indent=2,
            default=str,
        )

    except Exception as exc:
        _record_trace(
            dataset_id=dataset_id,
            status="error",
            where=where,
            out_fields=out_fields,
            count=0,
            notes=str(exc),
        )
        return json.dumps(
            {
                "error": str(exc),
                "dataset_id": dataset_id,
                "dataset_name": meta["name"],
                "source_url": meta["service_url"],
            },
            indent=2,
        )


def list_detroit_sources() -> str:
    """List all configured Detroit health datasets available to the agent."""
    payload = []
    for dataset_id, meta in DATASET_REGISTRY.items():
        payload.append(
            {
                "dataset_id": dataset_id,
                "name": meta["name"],
                "source_url": meta["service_url"],
                "default_layer": meta["default_layer"],
                "description": meta["description"],
            }
        )
    return json.dumps({"sources": payload}, indent=2)


def query_detroit_health_source(
    dataset_id: str,
    where: str = "1=1",
    out_fields: str = "*",
    limit: int = 50,
    order_by: str = "",
    include_geometry: bool = False,
) -> str:
    """Query a Detroit health dataset by id.

    Use this when a question needs custom filtering with WHERE clauses.
    """
    return _query_dataset(
        dataset_id=dataset_id,
        where=where,
        out_fields=out_fields,
        limit=limit,
        order_by=order_by,
        include_geometry=include_geometry,
    )


def query_air_quality_station_readings(
    where: str = "1=1",
    out_fields: str = "*",
    limit: int = 50,
    order_by: str = "",
) -> str:
    """Query Detroit air quality station readings.

    Fields: station_name, station_id, measured_at, aqi_date,
    pm25_measured_value, pm25_daily_avg, pm25_aqi, pm25_aqi_level_of_concern,
    pm10_measured_value, pm10_daily_avg, pm10_aqi, pm10_aqi_level_of_concern,
    wind_speed, wind_direction, temperature.

    Valid station_name values: 'Chandler Park Service Yard',
    'Crowell Recreation Center', 'DPD 11th Precinct', 'DPD 12th Precinct',
    'DPD 6th Precinct', 'DPD Harbor Master',
    'Joseph Walker Williams Recreation Center'.

    NO neighborhood/tract/district field — filter by station_name only.
    """
    return _query_dataset("air_quality", where=where, out_fields=out_fields, limit=limit, order_by=order_by)


def query_medically_underserved_areas_population(
    where: str = "1=1",
    out_fields: str = "*",
    limit: int = 50,
    order_by: str = "",
) -> str:
    """Query medically underserved areas and population fields.

    Fields: namelsad_10 (census tract name), muap (designation type),
    muap_index (underserved index score), srvc_area (service area name),
    tractce_10, geoid_10, intptlat_10, intptlon_10.

    Filter by srvc_area for geographic queries. Valid values:
    'Airport/Conner Service Area', 'Chene Service Area',
    'Dearborn Service Area', 'Eastside Service Area',
    'Harmony Village/Grandmont/Cerveny Service Area',
    'Low Inc - Brightmoor / Cody', 'Low Inc - Western Detroit',
    'Mackenzie/ Brooks Service Area', 'Northeast Detroit Service Area',
    'Pershing/Nolan/State Fair/Davison Service Area',
    'Southwest Detroit Service Area', 'Tireman/Chadsey Service Area',
    'Wayne Service Area'.

    Neighborhood mapping: Brightmoor/Cody → 'Low Inc - Brightmoor / Cody',
    Southwest/Mexicantown → 'Southwest Detroit Service Area',
    Eastside → 'Eastside Service Area', Grandmont/Rosedale → 'Harmony Village/Grandmont/Cerveny Service Area'.

    muap values: 'Medically Underserved Area', 'Medically Underserved Population'.
    """
    return _query_dataset("medically_underserved", where=where, out_fields=out_fields, limit=limit, order_by=order_by)


def query_hospitalization_diagnoses(
    where: str = "1=1",
    out_fields: str = "*",
    limit: int = 50,
    order_by: str = "",
) -> str:
    """Query leading diagnoses for hospitalizations.

    Fields: Principal_Diagnosis, Number_of_Hospitalizations,
    Percent_of_Hospitalizations, Hospitalization_Rate,
    Average_Number_of_Days_in_Hospi.

    CITYWIDE AGGREGATE — NO tract, neighborhood, district, or area field exists.
    Do NOT filter by geography. Use order_by='Number_of_Hospitalizations DESC' for ranking.

    Valid Principal_Diagnosis values: 'Heart Diseases', 'Diabetes Mellitus',
    'Septicemia', 'Injury and Poisoning', 'Females with Deliveries',
    'Newborns and Neonates (Less than 7 days)', 'Cancer (Malignant Neoplasms)',
    'Cerebrovascular Diseases', 'Chronic Obstructive Pulmonary Disease & Bronchiectasis',
    'Hypertension, excl. Hypertensive Heart Disease', 'Mood (affective) Disorders',
    'Renal Failure', 'Pneumonia', 'Asthma', 'All Hospitalizations'.
    """
    return _query_dataset("hospitalizations", where=where, out_fields=out_fields, limit=limit, order_by=order_by)


def query_school_based_health_centers(
    where: str = "1=1",
    out_fields: str = "*",
    limit: int = 50,
    order_by: str = "",
) -> str:
    """Query school based health center dataset.

    Fields: Site_Name, Sponsoring_Organization, Center_Type,
    Network_Hub_Site, Address, City, Phone, Primary_Contact, State_Funded.

    Valid Center_Type: 'School-Based', 'School-Linked',
    'School Wellness Program', 'Health Education Program'.

    NO neighborhood/tract/district field — filter by Site_Name or Center_Type.
    Use LIKE for partial name match: Site_Name LIKE '%Mumford%'.
    """
    return _query_dataset("school_health_centers", where=where, out_fields=out_fields, limit=limit, order_by=order_by)


def query_federally_qualified_health_centers(
    where: str = "1=1",
    out_fields: str = "*",
    limit: int = 50,
    order_by: str = "",
) -> str:
    """Query federally qualified health centers dataset.

    Fields: NAME (UPPERCASE), PHONE, Location_1, ZIP_CODE,
    Detroit_Neighborhoods (numeric code, NOT name),
    City_Council_Districts (1-7).

    For geographic queries use City_Council_Districts or ZIP_CODE.
    Example: City_Council_Districts='5' or ZIP_CODE='48210'.
    NAME values are UPPERCASE: 'CHASS', 'ADVANTAGE HEALTH CENTERS', etc.
    Detroit_Neighborhoods is a numeric code — do NOT use neighborhood names.
    """
    return _query_dataset(
        "federally_qualified_health_centers",
        where=where,
        out_fields=out_fields,
        limit=limit,
        order_by=order_by,
    )


def query_school_water_testing_results(
    where: str = "1=1",
    out_fields: str = "*",
    limit: int = 50,
    order_by: str = "",
) -> str:
    """Query charter and private schools water testing results.

    Fields: school_name, status, url, fix_plan_status, fix_plan_url.

    Valid status values: 'Acceptable', 'Elevated', 'Did not participate'.
    NO neighborhood/tract/district field — filter by school_name or status.
    Use LIKE for partial school name match: school_name LIKE '%Cesar Chavez%'.
    """
    return _query_dataset("school_water_testing", where=where, out_fields=out_fields, limit=limit, order_by=order_by)


def query_communicable_disease_by_quarter(
    where: str = "1=1",
    out_fields: str = "*",
    limit: int = 50,
    order_by: str = "",
) -> str:
    """Query confirmed communicable disease data by quarter.

    Fields: Disease, Total, F5_Quarter_Average,
    F10_1_17_12_31_17, F1_1_18_3_31_18, F4_1_18_6_30_18,
    F7_1_18_9_30_18, F10_1_18_12_31_18.

    CITYWIDE AGGREGATE — NO tract, neighborhood, or district field.
    Valid Disease examples: 'Influenza', 'Tuberculosis', 'Hepatitis C, Chronic',
    'Gonorrhea**', 'Chlamydia (Genital)**', 'Salmonellosis', 'West Nile Virus'.
    Use order_by='Total DESC' for ranking by total cases.
    """
    return _query_dataset("communicable_disease", where=where, out_fields=out_fields, limit=limit, order_by=order_by)


def query_school_locations(
    where: str = "1=1",
    out_fields: str = "*",
    limit: int = 50,
    order_by: str = "",
) -> str:
    """Query primary and secondary school locations in Detroit.

    Fields: ENTITY_NAME, ADDRESS, ZIP_CODE, GRADE_LEVELS,
    EDUCATIONAL_SETTINGS, ENTITY_TYPE, ENTITY_TYPE_CATEGORY,
    ENTITY_STATUS, RELIGIOUS_ORIENTATION, LOCAL_SCHOOL_DISTRICT.

    Valid ENTITY_TYPE values: 'LEA School', 'PSA School', 'Nonpublic School'.
    Valid ENTITY_TYPE_CATEGORY values: 'LEA', 'PSA', 'Nonpublic'.
    Valid ENTITY_STATUS values: 'Open-Active'.
    Valid LOCAL_SCHOOL_DISTRICT values: 'Detroit Public Schools Community District',
    'Detroit City School District', 'Hamtramck, School District of the City of', or NULL.
    Filter by ZIP_CODE for geographic focus (e.g. '48210' for Southwest Detroit).
    Use LIKE for partial name match: ENTITY_NAME LIKE '%Academy%'.
    """
    return _query_dataset("school_locations", where=where, out_fields=out_fields, limit=limit, order_by=order_by)


DETROIT_TOOLS = [
    list_detroit_sources,
    query_detroit_health_source,
    query_air_quality_station_readings,
    query_medically_underserved_areas_population,
    query_hospitalization_diagnoses,
    query_school_based_health_centers,
    query_federally_qualified_health_centers,
    query_school_water_testing_results,
    query_communicable_disease_by_quarter,
    query_school_locations,
]
