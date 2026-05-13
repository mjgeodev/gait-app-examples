---
name: river-water
description: River gauges, stream flow, and flood outlook data
keywords: river, flood, flooding, river level, stream flow, water level, river gauge, flood outlook, river forecast
---

# River & Water Data

## When to use
- User asks about river levels or flooding
- User asks "is there flood risk in [location]?"
- User asks about stream flow or river gauge readings
- User asks about long-range flood outlook

## Services

### River Gauges (current levels)
URL: `https://mapservices.weather.noaa.gov/eventdriven/rest/services/water/riv_gauges/MapServer`
- Point features (gauges) — **MUST use buffer_miles**
- `buffer_miles`: **30**

### NWM Stream Analysis
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/obs/NWM_Stream_Analysis/MapServer`
- National Water Model stream analysis
- May be line or point features — use buffer_miles=10

### Long Range Flood Outlook
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/long_range_flood_outlook/MapServer`
- Polygon layers — `buffer_miles`: **0**

### Significant River Flood Outlook
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/sig_riv_fld_outlk/MapServer`
- Polygon layers — `buffer_miles`: **0**

## Example Call (River Gauges)
```
query_noaa_mapserver(
    service_url="https://mapservices.weather.noaa.gov/eventdriven/rest/services/water/riv_gauges/MapServer",
    layer_id=0,
    latitude=37.03,
    longitude=-76.35,
    buffer_miles=30,
    out_fields="*",
    result_record_count=10
)
```

## Interpreting Results
- River gauges: look for `status` (normal, action, minor, moderate, major flooding)
- Look for `observed` or `forecast` stage/flow values
- Flood outlooks: categories like "likely", "possible", "below flood"
