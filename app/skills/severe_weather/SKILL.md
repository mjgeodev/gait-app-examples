---
name: severe-weather-outlook
description: SPC convective outlooks - severe thunderstorm risk categories and probabilities
keywords: severe weather, storms, tornado, hail, wind, SPC outlook, convective, thunderstorm risk, storm risk, severe risk
---

# Severe Weather Outlook (SPC)

## When to use
- User asks about severe weather risk, storm outlook, tornado/hail/wind risk
- User asks "will there be storms today/tomorrow?"
- User asks "what's the severe weather risk for [location]?"
- Any question about SPC outlooks or convective weather

## Service
URL: `https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/SPC_wx_outlks/MapServer`

## Layer IDs
### Day 1
- 1: Categorical Outlook (General Thunder, Marginal, Slight, Enhanced, Moderate, High)
- 2: Tornado Conditional Intensity
- 3: Probabilistic Tornado
- 4: Hail Conditional Intensity
- 5: Probabilistic Hail
- 6: Wind Conditional Intensity
- 7: Probabilistic Wind

### Day 2
- 9: Categorical Outlook
- 10-15: Same pattern as Day 1

### Day 3
- 17: Categorical Outlook
- 18: Severe Conditional Intensity
- 19: Probabilistic Severe

### Days 4-8
- 21-25: Probabilistic Outlook (one per day)

## Required Parameters
- `buffer_miles`: **0** (these are polygon layers, no buffer needed)
- `out_fields`: "dn,label,label2,valid,expire,issue"
- `where`: "1=1"

## Example Call
```
query_noaa_mapserver(
    service_url="https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/SPC_wx_outlks/MapServer",
    layer_id=1,
    latitude=35.47,
    longitude=-97.52,
    buffer_miles=0,
    out_fields="dn,label,label2,valid,expire,issue"
)
```

## Interpreting Results
- `dn` values for categorical layers: 2=General Thunder, 3=Marginal, 4=Slight, 5=Enhanced, 6=Moderate, 8=High
- For probabilistic layers: `dn` is the percent probability directly
- For conditional intensity: label "SIGN" means significant potential
- Query layer 1 first for quick risk assessment, then specific hazard layers for detail

## Shortcut
Use `query_spc_day1_outlook(latitude, longitude)` for quick Day 1 summary.
Use `query_spc_outlooks(latitude, longitude)` for ALL layers at once.
