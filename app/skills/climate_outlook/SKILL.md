---
name: climate-outlook
description: CPC temperature and precipitation outlooks (6-10 day, 8-14 day, monthly, seasonal)
keywords: climate outlook, 6-10 day, 8-14 day, above normal, below normal, monthly outlook, seasonal outlook, precipitation outlook, temperature outlook, CPC, long range
---

# Climate Outlooks (CPC)

## When to use, including but not limited to:
- User asks "will it be warmer/cooler than normal this week/month?"
- User asks about 6-10 day or 8-14 day temperature/precipitation outlook
- User asks about monthly or seasonal climate forecast
- User asks about above/below normal chances

## Services

### 6-10 Day Outlook
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_6_10_day_outlk/MapServer`
- Layer 0: Temperature outlook
- Layer 1: Precipitation outlook

### 8-14 Day Outlook
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_8_14_day_outlk/MapServer`
- Layer 0: Temperature outlook
- Layer 1: Precipitation outlook

### Monthly Outlooks
- Temp: `https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_mthly_temp_outlk/MapServer`
- Precip: `https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_mthly_precip_outlk/MapServer`

### Seasonal Outlooks
- Temp: `https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_sea_temp_outlk/MapServer`
- Precip: `https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_sea_precip_outlk/MapServer`

## Required Parameters
- `buffer_miles`: **0** (polygon layers)
- `out_fields`: "*"

## Example Call
```
query_noaa_mapserver(
    service_url="https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_6_10_day_outlk/MapServer",
    layer_id=0,
    latitude=37.03,
    longitude=-76.35,
    buffer_miles=0,
    out_fields="*"
)
```

## Response Fields
- `cat`: Category — "Above", "Normal", "Below"
- `prob`: Probability percentage
- `start_date` / `end_date`: Valid period

## Shortcuts
Use `query_cpc_6_10_day_outlook(latitude, longitude)` for both temp and precip at once.
Use `query_cpc_temperature_outlook(latitude, longitude)` for just temperature.
Use `query_cpc_precipitation_outlook(latitude, longitude)` for just precipitation.
