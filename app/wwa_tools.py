"""
NWS Watches, Warnings & Advisories (WWA) Tools.

Queries the NOAA National Weather Service Watch/Warn/Advisory MapServer
to determine active weather alerts for a given location.

MapServer: https://mapservices.weather.noaa.gov/eventdriven/rest/services/WWA/watch_warn_adv/MapServer
  Layer 0: CurrentWarnings (active warnings only)
  Layer 1: WatchesWarnings (all watches, warnings, advisories)
"""

import json
import time
import urllib.request
import urllib.parse
from typing import Any

BASE_URL = "https://mapservices.weather.noaa.gov/eventdriven/rest/services/WWA/watch_warn_adv/MapServer"

# Layer IDs
CURRENT_WARNINGS_LAYER = 0
ALL_WWA_LAYER = 1

# Severity classification for sorting/display
_SEVERITY_ORDER = {
    "Warning": 1,
    "Watch": 2,
    "Advisory": 3,
    "Statement": 4,
    "Outlook": 5,
}


def _get_severity(prod_type: str) -> int:
    """Get severity rank from prod_type string (lower = more severe)."""
    for key, rank in _SEVERITY_ORDER.items():
        if key in prod_type:
            return rank
    return 6


def _query_layer(layer_id: int, lon: float, lat: float) -> list[dict[str, Any]]:
    """Query a WWA layer with a point geometry and return features."""
    params = urllib.parse.urlencode({
        "geometry": f"{lon},{lat}",
        "geometryType": "esriGeometryPoint",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "prod_type,msg_type,phenom,sig,event,onset,ends,expiration,issuance,wfo,url",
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


def _format_alert(attrs: dict) -> str:
    """Format a single alert feature into a readable string."""
    prod_type = attrs.get("prod_type", "Unknown")
    onset = attrs.get("onset", "N/A")
    ends = attrs.get("ends") or attrs.get("expiration") or "N/A"
    wfo = attrs.get("wfo", "")
    url = attrs.get("url", "")

    line = f"**{prod_type}**"
    if onset != "N/A":
        line += f" | Onset: {onset}"
    if ends != "N/A":
        line += f" | Ends: {ends}"
    if wfo:
        line += f" | Office: {wfo}"
    return line


def query_active_alerts(latitude: float, longitude: float) -> str:
    """Query all active watches, warnings, and advisories for a location.

    Queries the NWS Watch/Warn/Advisory MapServer to find all active weather
    alerts (watches, warnings, advisories, statements) that cover the specified
    coordinates. Results are sorted by severity (warnings first, then watches,
    then advisories).

    :param latitude: The latitude of the location in decimal degrees (WGS84).
    :type latitude: float
    :param longitude: The longitude of the location in decimal degrees (WGS84).
    :type longitude: float
    :return: A formatted string listing all active alerts or indicating none exist.
    :rtype: str
    """
    try:
        features = _query_layer(ALL_WWA_LAYER, longitude, latitude)
    except Exception as e:
        return f"Weather alert query failed for ({latitude}, {longitude}): {e}"

    if not features:
        return (
            f"No active watches, warnings, or advisories for ({latitude}, {longitude}). "
            f"No weather alerts are currently in effect at this location."
        )

    # Sort by severity
    alerts = []
    for feat in features:
        attrs = feat.get("attributes", {})
        alerts.append((attrs, _get_severity(attrs.get("prod_type", ""))))
    alerts.sort(key=lambda x: x[1])

    lines = [f"Active Weather Alerts for ({latitude}, {longitude}):\n"]
    for attrs, _ in alerts:
        lines.append(f"• {_format_alert(attrs)}")

    lines.append(f"\nTotal: {len(alerts)} active alert(s)")
    return "\n".join(lines)


def query_current_warnings(latitude: float, longitude: float) -> str:
    """Query only current active warnings (not watches/advisories) for a location.

    Queries the CurrentWarnings layer which contains only the most urgent
    active warnings in effect right now at the specified coordinates.

    :param latitude: The latitude of the location in decimal degrees (WGS84).
    :type latitude: float
    :param longitude: The longitude of the location in decimal degrees (WGS84).
    :type longitude: float
    :return: A formatted string listing current warnings or indicating none exist.
    :rtype: str
    """
    try:
        features = _query_layer(CURRENT_WARNINGS_LAYER, longitude, latitude)
    except Exception as e:
        return f"Current warnings query failed for ({latitude}, {longitude}): {e}"

    if not features:
        return (
            f"No current warnings for ({latitude}, {longitude}). "
            f"No urgent weather warnings are in effect at this location right now."
        )

    alerts = []
    for feat in features:
        attrs = feat.get("attributes", {})
        alerts.append((attrs, _get_severity(attrs.get("prod_type", ""))))
    alerts.sort(key=lambda x: x[1])

    lines = [f"Current Warnings for ({latitude}, {longitude}):\n"]
    for attrs, _ in alerts:
        lines.append(f"• {_format_alert(attrs)}")

    lines.append(f"\nTotal: {len(alerts)} active warning(s)")
    return "\n".join(lines)
