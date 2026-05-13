import json, urllib.request, urllib.parse

# Hampton VA = 37.0299, -76.3452, buffer ~50 miles 
envelope = "-77.1,36.3,-75.6,37.8"

# Try multiple layers
for layer_id in [0, 10, 20, 30, 40, 50, 60]:
    url = f"https://mapservices.weather.noaa.gov/vector/rest/services/obs/surface_obs/MapServer/{layer_id}/query"
    params = urllib.parse.urlencode({
        "geometry": envelope,
        "geometryType": "esriGeometryEnvelope",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "*",
        "returnGeometry": "false",
        "inSR": "4326",
        "resultRecordCount": "5",
        "f": "json",
    })
    req = urllib.request.Request(f"{url}?{params}", headers={"User-Agent": "Mozilla/5.0"})
    try:
        resp = urllib.request.urlopen(req, timeout=20)
        data = json.loads(resp.read())
        if "error" in data:
            print(f"Layer {layer_id}: ERROR - {data['error'].get('message','?')}")
        else:
            features = data.get("features", [])
            print(f"Layer {layer_id}: {len(features)} features")
            if features:
                print(json.dumps(features[0]["attributes"], indent=2))
    except Exception as e:
        print(f"Layer {layer_id}: EXCEPTION - {e}")
