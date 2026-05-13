---
name: current-temperature
description: Get current temperature and surface weather observations for a location
keywords: temperature, temp, how hot, how cold, degrees, weather right now, current conditions, metar, observation, wind, dew point, pressure, visibility
---

# Current Temperature / Surface Observations

## When to use
- User asks "what's the temperature in [city]?"
- User asks "how hot/cold is it in [location]?"
- User asks "current weather conditions in [place]"
- User asks "what's the temp outside?"
- User asks about wind, visibility, pressure at a location

## Service
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/obs/surface_obs/MapServer`

## CRITICAL NOTES
- Layer 0 is a GROUP LAYER — do NOT query it (returns "Invalid or missing input parameters")
- Layers are scale-dependent duplicates: 10, 20, 30, 40, 50, 60
- **USE LAYER 30** — reliable coverage at most zoom levels
- These are POINT features (weather stations) — you MUST use buffer_miles
- Data comes from METAR reports at airports/weather stations

## Required Parameters
- `layer_id`: **30**
- `buffer_miles`: **50** (MUST use — searches for stations within 50 miles)
- `out_fields`: "*"
- `result_record_count`: 5 (get nearest few stations)

## Example Call
```
query_noaa_mapserver(
    service_url="https://mapservices.weather.noaa.gov/vector/rest/services/obs/surface_obs/MapServer",
    layer_id=30,
    latitude=37.03,
    longitude=-76.35,
    buffer_miles=50,
    out_fields="*",
    result_record_count=5
)
```

## Response Fields
- `temperature`: Air temperature in degrees Fahrenheit
- `dewpoint`: Dew point temperature in degrees Fahrenheit
- `winddir`: Wind direction in degrees (0=calm or north, 360=north)
- `windspeed`: Wind speed in knots
- `windgust`: Wind gust in knots (null if none)
- `sealevelpress`: Sea level pressure in millibars
- `visibility`: Visibility in statute miles
- `cloudcover`: Cloud cover in oktas (null if not reported)
- `sst`: Sea surface temperature (coastal stations only)
- `waveheight`: Wave height in feet (coastal/marine only)
- `stationname`: ICAO station ID (e.g., KORF = Norfolk International)
- `locationname`: Human-readable location name
- `rawdata`: Raw METAR string
- `timeobs`: Observation time (Unix epoch milliseconds)

## Interpreting Results
- Report the temperature from the closest/most relevant station
- Convert epoch time: divide by 1000, use datetime.fromtimestamp()
- Station IDs starting with K are US airports (KORF=Norfolk, KPVG=Hampton Roads)
- Wind speed 0 with direction 0 means "calm"
- If no results at buffer_miles=50, try buffer_miles=100

