"""
SPC Weather Outlook Tools — Query NOAA Storm Prediction Center MapServer.

Queries the SPC Weather Outlooks MapServer for a given lat/lon to determine
what severe weather categories and probabilities apply to that location.

MapServer: https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/SPC_wx_outlks/MapServer
"""

import json
import urllib.request
import urllib.parse
import time
from typing import Any

# ── MapServer Configuration ────────────────────────────────────────────────
BASE_URL = "https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/SPC_wx_outlks/MapServer"

# Feature layer IDs and their descriptions
LAYERS = {
    # Day 1
    1: "Day 1 Categorical Outlook",
    2: "Day 1 Tornado Conditional Intensity",
    3: "Day 1 Probabilistic Tornado",
    4: "Day 1 Hail Conditional Intensity",
    5: "Day 1 Probabilistic Hail",
    6: "Day 1 Wind Conditional Intensity",
    7: "Day 1 Probabilistic Wind",
    # Day 2
    9: "Day 2 Categorical Outlook",
    10: "Day 2 Tornado Conditional Intensity",
    11: "Day 2 Probabilistic Tornado",
    12: "Day 2 Hail Conditional Intensity",
    13: "Day 2 Probabilistic Hail",
    14: "Day 2 Wind Conditional Intensity",
    15: "Day 2 Probabilistic Wind",
    # Day 3
    17: "Day 3 Categorical Outlook",
    18: "Day 3 Severe Conditional Intensity",
    19: "Day 3 Probabilistic Severe",
    # Days 4-8
    21: "Day 4 Probabilistic Outlook",
    22: "Day 5 Probabilistic Outlook",
    23: "Day 6 Probabilistic Outlook",
    24: "Day 7 Probabilistic Outlook",
    25: "Day 8 Probabilistic Outlook",
}

# Decode dn values for categorical outlook layers
CATEGORICAL_DN = {
    2: "General Thunderstorm",
    3: "Marginal Risk",
    4: "Slight Risk",
    5: "Enhanced Risk",
    6: "Moderate Risk",
    8: "High Risk",
}

# For probabilistic layers, dn is the percent probability directly
# For conditional intensity, "SIGN" means significant potential


def _query_layer(layer_id: int, lon: float, lat: float) -> list[dict[str, Any]]:
    """Query a single MapServer layer with a point geometry and return features."""
    params = urllib.parse.urlencode({
        "geometry": f"{lon},{lat}",
        "geometryType": "esriGeometryPoint",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "dn,label,label2,valid,expire,issue",
        "returnGeometry": "false",
        "inSR": "4326",
        "f": "json",
    })
    url = f"{BASE_URL}/{layer_id}/query?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (GAIT-WeatherTool/1.0)"})
    # Retry up to 2 times for transient 502/503 errors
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


def _interpret_feature(layer_id: int, layer_name: str, attrs: dict) -> str:
    """Produce a human-readable interpretation of a feature's attributes."""
    dn = attrs.get("dn")
    label = attrs.get("label") or attrs.get("label2") or ""
    valid = attrs.get("valid", "")
    expire = attrs.get("expire", "")

    # Categorical layers (1, 9, 17)
    if layer_id in (1, 9, 17):
        category = CATEGORICAL_DN.get(dn, f"Unknown (dn={dn})")
        desc = f"{layer_name}: **{category}**"
    # Conditional intensity layers
    elif "Conditional Intensity" in layer_name:
        if label:
            desc = f"{layer_name}: {label}"
        else:
            desc = f"{layer_name}: Significant (dn={dn})" if dn == 10 else f"{layer_name}: dn={dn}"
    # Probabilistic layers
    else:
        pct = label if label else f"{dn}%"
        desc = f"{layer_name}: {pct} probability"

    if valid and expire:
        desc += f" (Valid: {valid} — Expires: {expire})"
    return desc


def query_spc_outlooks(latitude: float, longitude: float) -> str:
    """Query ALL SPC Weather Outlook layers for a given location.

    Performs a spatial intersection query against the NOAA Storm Prediction
    Center MapServer to determine what severe weather outlooks, risk categories,
    and probability levels apply to the specified coordinates.

    Args:
        latitude: The latitude of the location (decimal degrees, WGS84).
        longitude: The longitude of the location (decimal degrees, WGS84).

    Returns:
        A formatted string summarizing all active weather outlooks at that location,
        or a message indicating no active outlooks.
    """
    results: list[str] = []
    errors: list[str] = []

    for layer_id, layer_name in LAYERS.items():
        try:
            features = _query_layer(layer_id, longitude, latitude)
            for feat in features:
                attrs = feat.get("attributes", {})
                interpretation = _interpret_feature(layer_id, layer_name, attrs)
                results.append(interpretation)
        except Exception as e:
            errors.append(f"{layer_name}: query failed ({e})")

    if not results and not errors:
        return (
            f"No active SPC weather outlooks found for coordinates "
            f"({latitude}, {longitude}). This location is currently outside "
            f"all convective outlook polygons — no elevated severe weather risk."
        )

    output_parts = []
    output_parts.append(f"SPC Weather Outlooks for ({latitude}, {longitude}):\n")
    if results:
        output_parts.append("\n".join(f"• {r}" for r in results))
    if errors:
        output_parts.append("\nQuery issues:\n" + "\n".join(f"⚠ {e}" for e in errors))
    return "\n".join(output_parts)


def query_spc_day1_outlook(latitude: float, longitude: float) -> str:
    """Query Day 1 SPC Weather Outlook layers for a given location.

    Performs a focused spatial query on Day 1 layers only (categorical risk,
    tornado/hail/wind probabilities and conditional intensities) to determine
    the immediate severe weather risk at the specified coordinates.

    Args:
        latitude: The latitude of the location (decimal degrees, WGS84).
        longitude: The longitude of the location (decimal degrees, WGS84).

    Returns:
        A formatted string summarizing Day 1 weather outlook at that location.
    """
    day1_layers = {k: v for k, v in LAYERS.items() if k <= 7}
    results: list[str] = []

    for layer_id, layer_name in day1_layers.items():
        try:
            features = _query_layer(layer_id, longitude, latitude)
            for feat in features:
                attrs = feat.get("attributes", {})
                interpretation = _interpret_feature(layer_id, layer_name, attrs)
                results.append(interpretation)
        except Exception as e:
            results.append(f"{layer_name}: query failed ({e})")

    if not results:
        return (
            f"No Day 1 convective outlooks for ({latitude}, {longitude}). "
            f"No elevated severe weather risk in the next 24 hours."
        )

    output = f"Day 1 SPC Convective Outlook for ({latitude}, {longitude}):\n\n"
    output += "\n".join(f"• {r}" for r in results)
    return output


def query_spc_extended_outlook(latitude: float, longitude: float) -> str:
    """Query Day 2 through Day 8 SPC Weather Outlook layers for a given location.

    Checks extended forecast outlooks (Days 2-8) to determine if any severe
    weather probabilities exist at the specified coordinates in the coming week.

    Args:
        latitude: The latitude of the location (decimal degrees, WGS84).
        longitude: The longitude of the location (decimal degrees, WGS84).

    Returns:
        A formatted string summarizing extended weather outlook at that location.
    """
    extended_layers = {k: v for k, v in LAYERS.items() if k >= 9}
    results: list[str] = []

    for layer_id, layer_name in extended_layers.items():
        try:
            features = _query_layer(layer_id, longitude, latitude)
            for feat in features:
                attrs = feat.get("attributes", {})
                interpretation = _interpret_feature(layer_id, layer_name, attrs)
                results.append(interpretation)
        except Exception as e:
            results.append(f"{layer_name}: query failed ({e})")

    if not results:
        return (
            f"No extended convective outlooks (Days 2-8) for ({latitude}, {longitude}). "
            f"No elevated severe weather risk in the extended forecast period."
        )

    output = f"Extended SPC Outlook (Days 2-8) for ({latitude}, {longitude}):\n\n"
    output += "\n".join(f"• {r}" for r in results)
    return output
