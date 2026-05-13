---
name: winter-weather
description: Winter Storm Severity Index (WSSI) and winter weather products
keywords: winter storm, snow, ice, blizzard, WSSI, winter severity, winter weather, nor'easter, ice storm, freezing
---

# Winter Weather

## When to use
- User asks about winter storm risk or severity
- User asks "will it snow?"
- User asks about ice storms, blizzard risk
- User asks about Winter Storm Severity Index

## Services

### WSSI (Winter Storm Severity Index)
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/wpc_wssi/MapServer`
- Composite severity index — overall winter storm impact

### WSSI Probabilistic
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/wpc_wssi_p/MapServer`
- Probabilistic components (snow amount, ice, blowing snow, ground blizzard, flash freeze)

## Required Parameters
- `buffer_miles`: **0** (polygon layers)
- `out_fields`: "*"
- Use `list_noaa_mapserver_layers` for current layer IDs

## Example Call
```
query_noaa_mapserver(
    service_url="https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/wpc_wssi/MapServer",
    layer_id=0,
    latitude=39.0,
    longitude=-77.0,
    buffer_miles=0,
    out_fields="*"
)
```

## Interpreting Results
- WSSI categories: Limited, Minor, Moderate, Major, Extreme
- No features = no winter storm threat for that location
- During summer months, these services will typically return no data
