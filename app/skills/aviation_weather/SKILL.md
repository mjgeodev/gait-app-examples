---
name: aviation-weather
description: Aviation weather including SIGMETs, AIRMETs, METARs, and turbulence
keywords: aviation, SIGMET, AIRMET, turbulence, icing, METAR, TAF, ceiling, flight conditions, pilot, airport weather, IFR, VFR
---

# Aviation Weather

## When to use
- User asks about aviation weather or flight conditions
- User asks about turbulence, icing, SIGMETs
- User asks "is it safe to fly?"
- User asks about airport conditions (IFR/VFR)

## Service
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/aviation/awc_aviation_weather/MapServer`

## Required Parameters
- Use `list_noaa_mapserver_layers` first — layers vary by product type
- Some layers are polygons (SIGMETs, AIRMETs) → `buffer_miles`: **0**
- Some layers are points (station obs) → `buffer_miles`: **50**
- `out_fields`: "*"

## Example Call
```
query_noaa_mapserver(
    service_url="https://mapservices.weather.noaa.gov/vector/rest/services/aviation/awc_aviation_weather/MapServer",
    layer_id=0,
    latitude=37.03,
    longitude=-76.35,
    buffer_miles=0,
    out_fields="*"
)
```

## Interpreting Results
- SIGMETs: Significant meteorological hazards (thunderstorms, turbulence, icing, volcanic ash)
- AIRMETs: Less severe but widespread conditions
- IFR = Instrument Flight Rules (low visibility/ceiling), VFR = Visual Flight Rules (good conditions)
- Look for `hazard_type`, `severity`, `altitude` fields
