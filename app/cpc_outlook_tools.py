"""
CPC 6-10 Day Temperature & Precipitation Outlook Tools.

Queries the NOAA Climate Prediction Center (CPC) 6-10 Day Outlook MapServer
to determine temperature and precipitation forecasts for a given location.

MapServer: https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_6_10_day_outlk/MapServer
  Layer 0: CPC 6-10 Day Temperature Outlook
  Layer 1: CPC 6-10 Day Precipitation Outlook
"""

import json
import time
import urllib.request
import urllib.parse
from typing import Any

BASE_URL = "https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_6_10_day_outlk/MapServer"

# Layer IDs
TEMP_LAYER = 0
PRECIP_LAYER = 1


def _query_layer(layer_id: int, lon: float, lat: float) -> list[dict[str, Any]]:
    """Query a CPC layer with a point geometry and return features."""
    params = urllib.parse.urlencode({
        "geometry": f"{lon},{lat}",
        "geometryType": "esriGeometryPoint",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "cat,prob,fcst_date,start_date,end_date",
        "returnGeometry": "false",
        "inSR": "4326",
        "f": "json",
    })
    url = f"{BASE_URL}/{layer_id}/query?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (GAIT-WeatherTool/1.0)"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data.get("features", [])
        except urllib.error.HTTPError as e:
            if e.code in (502, 503) and attempt < 2:
                time.sleep(0.5 * (attempt + 1))
                continue
            raise
    return []


def _epoch_to_date(epoch_ms: int) -> str:
    """Convert epoch milliseconds to YYYY-MM-DD string."""
    if not epoch_ms:
        return "N/A"
    import datetime
    return datetime.datetime.utcfromtimestamp(epoch_ms / 1000).strftime("%Y-%m-%d")


def _interpret_outlook(layer_name: str, features: list[dict[str, Any]]) -> str:
    """Interpret CPC outlook features into human-readable text."""
    if not features:
        return f"{layer_name}: Near Normal (no elevated signal)"

    results = []
    for feat in features:
        attrs = feat.get("attributes", {})
        cat = attrs.get("cat", "Unknown")
        prob = attrs.get("prob")
        start_date = _epoch_to_date(attrs.get("start_date"))
        end_date = _epoch_to_date(attrs.get("end_date"))

        if cat == "Normal":
            desc = f"Near Normal ({prob}% confidence)"
        else:
            desc = f"{cat} Normal ({prob}% probability)"

        results.append(f"• {layer_name}: **{desc}** (Period: {start_date} to {end_date})")

    return "\n".join(results)


def query_cpc_6_10_day_outlook(latitude: float, longitude: float) -> str:
    """Query the CPC 6-10 Day Temperature and Precipitation Outlook for a location.

    Queries the NOAA Climate Prediction Center 6-10 Day Outlook to determine
    whether temperatures and precipitation are forecasted to be above normal,
    near normal, or below normal at the specified coordinates, along with the
    probability confidence level.

    :param latitude: The latitude of the location in decimal degrees (WGS84).
    :type latitude: float
    :param longitude: The longitude of the location in decimal degrees (WGS84).
    :type longitude: float
    :return: A formatted string with temperature and precipitation outlook.
    :rtype: str
    """
    temp_results = []
    precip_results = []
    errors = []

    # Query temperature layer
    try:
        temp_features = _query_layer(TEMP_LAYER, longitude, latitude)
        temp_results.append(_interpret_outlook("Temperature", temp_features))
    except Exception as e:
        errors.append(f"Temperature query failed: {e}")

    # Query precipitation layer
    try:
        precip_features = _query_layer(PRECIP_LAYER, longitude, latitude)
        precip_results.append(_interpret_outlook("Precipitation", precip_features))
    except Exception as e:
        errors.append(f"Precipitation query failed: {e}")

    if not temp_results and not precip_results and errors:
        return f"CPC 6-10 Day Outlook query failed for ({latitude}, {longitude}): " + "; ".join(errors)

    output = f"CPC 6-10 Day Outlook for ({latitude}, {longitude}):\n\n"
    if temp_results:
        output += "\n".join(temp_results) + "\n"
    if precip_results:
        output += "\n".join(precip_results) + "\n"
    if errors:
        output += "\nIssues: " + "; ".join(errors)
    return output.strip()


def query_cpc_temperature_outlook(latitude: float, longitude: float) -> str:
    """Query the CPC 6-10 Day Temperature Outlook only for a location.

    Determines whether temperatures are forecasted to be above, near, or below
    normal for the 6-10 day period at the specified coordinates.

    :param latitude: The latitude of the location in decimal degrees (WGS84).
    :type latitude: float
    :param longitude: The longitude of the location in decimal degrees (WGS84).
    :type longitude: float
    :return: A formatted string with the temperature outlook.
    :rtype: str
    """
    try:
        features = _query_layer(TEMP_LAYER, longitude, latitude)
    except Exception as e:
        return f"Temperature outlook query failed for ({latitude}, {longitude}): {e}"

    if not features:
        return (
            f"CPC 6-10 Day Temperature for ({latitude}, {longitude}): "
            f"Near Normal — no above/below signal in the forecast period."
        )

    output = f"CPC 6-10 Day Temperature Outlook for ({latitude}, {longitude}):\n\n"
    output += _interpret_outlook("Temperature", features)
    return output


def query_cpc_precipitation_outlook(latitude: float, longitude: float) -> str:
    """Query the CPC 6-10 Day Precipitation Outlook only for a location.

    Determines whether precipitation is forecasted to be above, near, or below
    normal for the 6-10 day period at the specified coordinates.

    :param latitude: The latitude of the location in decimal degrees (WGS84).
    :type latitude: float
    :param longitude: The longitude of the location in decimal degrees (WGS84).
    :type longitude: float
    :return: A formatted string with the precipitation outlook.
    :rtype: str
    """
    try:
        features = _query_layer(PRECIP_LAYER, longitude, latitude)
    except Exception as e:
        return f"Precipitation outlook query failed for ({latitude}, {longitude}): {e}"

    if not features:
        return (
            f"CPC 6-10 Day Precipitation for ({latitude}, {longitude}): "
            f"Near Normal — no above/below signal in the forecast period."
        )

    output = f"CPC 6-10 Day Precipitation Outlook for ({latitude}, {longitude}):\n\n"
    output += _interpret_outlook("Precipitation", features)
    return output
