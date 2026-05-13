---
name: precipitation-forecast
description: Quantitative precipitation forecast (QPF) and winter precipitation probabilities
keywords: rain, rainfall, precipitation, QPF, how much rain, inches of rain, snow, ice, winter precip, freezing rain, sleet
---

# Precipitation Forecast (QPF)

## When to use
- User asks "how much rain will we get?"
- User asks about expected rainfall amounts
- User asks about snow/ice/winter precipitation probabilities
- User asks "will it rain tomorrow?" (amounts, not just yes/no)

## Services

### WPC Quantitative Precipitation Forecast (QPF)
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/precip/wpc_qpf/MapServer`
- Use `list_noaa_mapserver_layers` to get available time periods
- Typical layers: Day 1, Day 2, Day 3, Days 1-3, Days 4-5, etc.

### WPC Probabilistic Winter Precipitation
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/precip/wpc_prob_winter_precip/MapServer`
- Probability of exceeding certain snow/ice thresholds

## Required Parameters
- `buffer_miles`: **0** (polygon layers)
- `out_fields`: "*"

## Example Call
```
query_noaa_mapserver(
    service_url="https://mapservices.weather.noaa.gov/vector/rest/services/precip/wpc_qpf/MapServer",
    layer_id=1,
    latitude=37.03,
    longitude=-76.35,
    buffer_miles=0,
    out_fields="*"
)
```

## Interpreting Results
- QPF values are typically in inches of liquid equivalent
- Look for fields like `qpf`, `pop` (probability of precipitation)
- Winter precip has probability thresholds (e.g., >4" snow, >0.25" ice)
