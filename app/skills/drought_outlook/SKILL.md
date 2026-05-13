---
name: drought-outlook
description: CPC drought outlook and drought monitoring
keywords: drought, dry conditions, drought outlook, drought monitor, water shortage, dry spell
---

# Drought Outlook

## When to use
- User asks about drought conditions
- User asks "is there a drought in [location]?"
- User asks about drought forecast or outlook

## Service
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_drought_outlk/MapServer`

## Required Parameters
- `buffer_miles`: **0** (polygon layers)
- `out_fields`: "*"
- Use `list_noaa_mapserver_layers` to discover current layer IDs

## Example Call
```
query_noaa_mapserver(
    service_url="https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_drought_outlk/MapServer",
    layer_id=0,
    latitude=35.47,
    longitude=-97.52,
    buffer_miles=0,
    out_fields="*"
)
```

## Interpreting Results
- Categories: Drought persists, Drought develops, Drought improves, Drought removal likely
- If no features returned: location is not in any drought outlook area (no drought expected)
