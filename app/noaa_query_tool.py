"""
Universal NOAA MapServer Query Tool — query ANY NWS/NCEP ArcGIS REST service.

This single tool enables a GAIT UAgent to spatially query any layer from any
NOAA MapServer endpoint using point-in-polygon intersection. The agent supplies
the service URL, layer ID, coordinates, and optional filters.

It also provides a discovery tool to list available layers on any service.

Service catalog (all MapServer endpoints):

VECTOR SERVER (https://mapservices.weather.noaa.gov/vector/rest/services):
  outlooks/SPC_wx_outlks         — SPC Severe Weather Outlooks (Day 1-8)
  outlooks/cpc_6_10_day_outlk    — CPC 6-10 Day Temp/Precip Outlook
  outlooks/cpc_8_14_day_outlk    — CPC 8-14 Day Temp/Precip Outlook
  outlooks/cpc_drought_outlk     — CPC Drought Outlook
  outlooks/cpc_mthly_temp_outlk  — CPC Monthly Temperature Outlook
  outlooks/cpc_mthly_precip_outlk— CPC Monthly Precipitation Outlook
  outlooks/cpc_sea_temp_outlk    — CPC Seasonal Temperature Outlook
  outlooks/cpc_sea_precip_outlk  — CPC Seasonal Precipitation Outlook
  outlooks/long_range_flood_outlook — Long Range Flood Outlook
  outlooks/sig_riv_fld_outlk     — Significant River Flood Outlook
  outlooks/natl_fcst_wx_chart    — National Forecast Weather Chart
  outlooks/spc_mesoscale_discussion — SPC Mesoscale Discussion
  outlooks/wpc_wssi              — Winter Storm Severity Index
  outlooks/wpc_wssi_p            — Winter Storm Severity Index (Probabilistic)
  outlooks/marine_beachforecast  — Marine Beach Forecast
  outlooks/marine_beachforecast_summary — Marine Beach Forecast Summary
  hazards/cpc_weather_hazards    — CPC Weather Hazards Outlook
  hazards/wpc_precip_hazards     — WPC Precipitation Hazards
  fire_weather/SPC_firewx        — SPC Fire Weather Outlook
  fire_weather/nws_fire_weather_spot — NWS Fire Weather Spot Forecasts
  precip/wpc_qpf                 — WPC Quantitative Precipitation Forecast
  precip/wpc_prob_winter_precip  — WPC Probabilistic Winter Precip
  obs/surface_obs                — Surface Weather Observations
  obs/nws_local_storm_reports    — Local Storm Reports
  obs/NWM_Stream_Analysis        — NWM Stream Flow Analysis
  aviation/awc_aviation_weather  — Aviation Weather (METARs, TAFs, SIGMETs)

EVENT-DRIVEN SERVER (https://mapservices.weather.noaa.gov/eventdriven/rest/services):
  WWA/watch_warn_adv             — Watches, Warnings, Advisories
  water/riv_gauges               — River Gauges
  radar/radar_base_reflectivity  — Radar Base Reflectivity
"""

import json
import urllib.request
import urllib.parse
import time


# ── Allowed base URLs (security: only permit known NOAA servers) ───────────
_ALLOWED_HOSTS = {
    "mapservices.weather.noaa.gov",
    "opengeo.ncep.noaa.gov",
}


def _validate_url(url: str) -> str:
    """Ensure the URL points to an allowed NOAA host."""
    parsed = urllib.parse.urlparse(url)
    if parsed.hostname not in _ALLOWED_HOSTS:
        raise ValueError(
            f"URL host '{parsed.hostname}' is not an allowed NOAA service. "
            f"Allowed: {_ALLOWED_HOSTS}"
        )
    return url.rstrip("/")


def _http_get_json(url: str, timeout: int = 20) -> dict:
    """GET a URL with retries for transient 502/503 errors."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (GAIT-NOAATool/1.0)"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (502, 503) and attempt < 2:
                time.sleep(0.5 * (attempt + 1))
                continue
            raise
    return {}


def query_noaa_mapserver(
    service_url: str,
    layer_id: int,
    latitude: float,
    longitude: float,
    out_fields: str = "*",
    where: str = "1=1",
    result_record_count: int = 50,
    buffer_miles: float = 0.0,
) -> str:
    """Query any NOAA ArcGIS MapServer layer with a spatial intersect at a location.

    This is a universal tool for querying any NOAA/NWS ArcGIS REST MapServer
    or FeatureServer endpoint. It performs a spatial intersection query using
    the provided latitude/longitude to find features that intersect that location.

    IMPORTANT: For point-based layers (weather stations, river gauges, storm reports),
    you MUST set buffer_miles (e.g. 25) to search within a radius. Without a buffer,
    point features will only match if a station is at the exact coordinates.

    Use this tool to get weather data from any of these service categories:
    - Severe weather outlooks (SPC Day 1-8 convective outlooks)
    - Climate outlooks (CPC 6-10/8-14 day, monthly, seasonal, drought)
    - Watches, Warnings & Advisories
    - Fire weather outlooks
    - Precipitation forecasts (QPF, winter precip probabilities)
    - Weather hazards (CPC hazards, WPC precip hazards)
    - River/water data (flood outlooks, river gauges, stream analysis)
    - Aviation weather (SIGMETs, AIRMETs, METARs)
    - Radar data
    - Surface observations and local storm reports
    - Marine/beach forecasts
    - Winter Storm Severity Index (WSSI)
    - Mesoscale discussions

    Available services (use the path after the base):
      Vector base: https://mapservices.weather.noaa.gov/vector/rest/services/
        outlooks/SPC_wx_outlks/MapServer — SPC severe convective
        outlooks/cpc_6_10_day_outlk/MapServer — CPC 6-10 day
        outlooks/cpc_8_14_day_outlk/MapServer — CPC 8-14 day
        outlooks/cpc_drought_outlk/MapServer — Drought outlook
        outlooks/cpc_mthly_temp_outlk/MapServer — Monthly temp
        outlooks/cpc_mthly_precip_outlk/MapServer — Monthly precip
        outlooks/cpc_sea_temp_outlk/MapServer — Seasonal temp
        outlooks/cpc_sea_precip_outlk/MapServer — Seasonal precip
        outlooks/long_range_flood_outlook/MapServer — Flood outlook
        outlooks/sig_riv_fld_outlk/MapServer — Significant river flooding
        outlooks/natl_fcst_wx_chart/MapServer — National forecast chart
        outlooks/spc_mesoscale_discussion/MapServer — Mesoscale discussions
        outlooks/wpc_wssi/MapServer — Winter Storm Severity Index
        outlooks/wpc_wssi_p/MapServer — WSSI probabilistic
        outlooks/marine_beachforecast/MapServer — Beach hazards
        hazards/cpc_weather_hazards/MapServer — CPC weather hazards
        hazards/wpc_precip_hazards/MapServer — WPC precip hazards
        fire_weather/SPC_firewx/MapServer — SPC fire weather
        fire_weather/nws_fire_weather_spot/MapServer — Spot fire forecasts
        precip/wpc_qpf/MapServer — QPF (rain amounts)
        precip/wpc_prob_winter_precip/MapServer — Winter precip prob
        obs/surface_obs/MapServer — Surface observations (USE buffer_miles=25)
        obs/nws_local_storm_reports/MapServer — Local storm reports (USE buffer_miles=50)
        obs/NWM_Stream_Analysis/MapServer — Stream flow
        aviation/awc_aviation_weather/MapServer — Aviation weather

      Event-driven base: https://mapservices.weather.noaa.gov/eventdriven/rest/services/
        WWA/watch_warn_adv/MapServer — All watches/warnings/advisories
        water/riv_gauges/MapServer — River gauges (USE buffer_miles=25)
        radar/radar_base_reflectivity/MapServer — Radar reflectivity

    Args:
        service_url: Full MapServer or FeatureServer URL, e.g.
            "https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/SPC_wx_outlks/MapServer"
        layer_id: The numeric layer ID to query (use list_noaa_mapserver_layers to discover).
            Common examples: 0 for the first layer, 1 for second, etc.
        latitude: Location latitude in decimal degrees (WGS84).
        longitude: Location longitude in decimal degrees (WGS84).
        out_fields: Comma-separated field names to return, or "*" for all fields.
        where: Optional SQL WHERE clause to filter features (default "1=1" = no filter).
        result_record_count: Max number of features to return (default 50).
        buffer_miles: Search radius in miles around the point. Use 0 for polygon layers
            (outlooks, warnings). Use 20-50 for point layers (stations, gauges, reports).

    Returns:
        JSON string with the query results including feature attributes,
        or an error message if the query fails.
    """
    base = _validate_url(service_url)

    # Build geometry and spatial params
    if buffer_miles > 0:
        # Use an envelope (bounding box) around the point as the search area.
        # ~1 degree latitude ≈ 69 miles; longitude varies by latitude.
        import math
        lat_offset = buffer_miles / 69.0
        lon_offset = buffer_miles / (69.0 * math.cos(math.radians(latitude)))
        envelope = (
            f"{longitude - lon_offset},{latitude - lat_offset},"
            f"{longitude + lon_offset},{latitude + lat_offset}"
        )
        params = urllib.parse.urlencode({
            "geometry": envelope,
            "geometryType": "esriGeometryEnvelope",
            "spatialRel": "esriSpatialRelIntersects",
            "where": where,
            "outFields": out_fields,
            "returnGeometry": "false",
            "inSR": "4326",
            "resultRecordCount": str(result_record_count),
            "f": "json",
        })
    else:
        params = urllib.parse.urlencode({
            "geometry": f"{longitude},{latitude}",
            "geometryType": "esriGeometryPoint",
            "spatialRel": "esriSpatialRelIntersects",
            "where": where,
            "outFields": out_fields,
            "returnGeometry": "false",
            "inSR": "4326",
            "resultRecordCount": str(result_record_count),
            "f": "json",
        })

    url = f"{base}/{layer_id}/query?{params}"

    try:
        data = _http_get_json(url)
    except Exception as e:
        return json.dumps({"error": str(e), "url": url})

    # Check for ArcGIS error response
    if "error" in data:
        return json.dumps({
            "error": data["error"].get("message", "Unknown service error"),
            "details": data["error"].get("details", []),
            "service_url": service_url,
            "layer_id": layer_id,
        })

    features = data.get("features", [])
    fields = data.get("fields", [])

    # Build a clean result
    result = {
        "service": service_url,
        "layer_id": layer_id,
        "location": {"latitude": latitude, "longitude": longitude},
        "feature_count": len(features),
        "features": [f.get("attributes", {}) for f in features],
    }

    # Include field metadata if available (helps the agent interpret results)
    if fields:
        result["field_info"] = [
            {"name": f["name"], "alias": f.get("alias", f["name"]), "type": f.get("type", "")}
            for f in fields
        ]

    if not features:
        result["message"] = (
            "No features found at this location for the specified layer. "
            "The location may be outside the coverage area, or there may be "
            "no active data for this product at this time."
        )

    return json.dumps(result, indent=2, default=str)


def list_noaa_mapserver_layers(service_url: str) -> str:
    """List all available layers on a NOAA MapServer or FeatureServer endpoint.

    Use this tool to discover what layer IDs are available before querying.
    It returns each layer's ID, name, and geometry type so you know which
    layer_id to pass to query_noaa_mapserver.

    Args:
        service_url: Full MapServer or FeatureServer URL, e.g.
            "https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/SPC_wx_outlks/MapServer"

    Returns:
        JSON string listing all layers with their IDs and names.
    """
    base = _validate_url(service_url)
    url = f"{base}?f=json"

    try:
        data = _http_get_json(url)
    except Exception as e:
        return json.dumps({"error": str(e), "url": url})

    layers = data.get("layers", [])
    tables = data.get("tables", [])

    result = {
        "service": service_url,
        "service_description": data.get("serviceDescription", ""),
        "layers": [
            {
                "id": lyr["id"],
                "name": lyr["name"],
                "type": lyr.get("geometryType", lyr.get("type", "unknown")),
                "min_scale": lyr.get("minScale", 0),
                "max_scale": lyr.get("maxScale", 0),
            }
            for lyr in layers
        ],
    }

    if tables:
        result["tables"] = [{"id": t["id"], "name": t["name"]} for t in tables]

    return json.dumps(result, indent=2, default=str)


# ── Exported tool list ─────────────────────────────────────────────────────
NOAA_TOOLS = [query_noaa_mapserver, list_noaa_mapserver_layers]
