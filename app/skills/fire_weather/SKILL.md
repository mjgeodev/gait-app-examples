---
name: fire-weather
description: SPC fire weather outlooks and spot forecasts for wildfire risk
keywords: fire weather, wildfire, fire risk, dry lightning, critical fire, red flag, fire forecast, SPC fire
---

# Fire Weather Outlook

## When to use, including but not limited to:
- User asks about fire weather risk or wildfire conditions
- User asks "is there a red flag warning?"
- User asks about critical fire weather outlook
- User asks about fire danger for a location

## Services

### SPC Fire Weather Outlook
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/fire_weather/SPC_firewx/MapServer`
- Use `list_noaa_mapserver_layers` to discover layer IDs (they change with product updates)
- Typical layers: Day 1 Critical, Day 1 Extremely Critical, Day 2, etc.

### NWS Fire Weather Spot Forecasts
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/fire_weather/nws_fire_weather_spot/MapServer`

## Required Parameters
- `buffer_miles`: **0** (polygon layers for outlooks)
- `out_fields`: "*"

## Example Call
```
query_noaa_mapserver(
    service_url="https://mapservices.weather.noaa.gov/vector/rest/services/fire_weather/SPC_firewx/MapServer",
    layer_id=0,
    latitude=34.05,
    longitude=-118.24,
    buffer_miles=0,
    out_fields="*"
)
```

## Interpreting Results
- Risk categories: Elevated, Critical, Extremely Critical
- Similar to SPC convective: check if location falls within any fire weather polygon
- No features = no elevated fire weather risk at that location
