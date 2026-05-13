---
name: watches-warnings-advisories
description: Active NWS watches, warnings, and advisories for a location
keywords: warning, watch, advisory, alert, tornado warning, severe thunderstorm warning, flash flood, winter storm, hazard, NWS alert, weather alert
---

# Watches, Warnings & Advisories (WWA)

## When to use
- User asks "are there any warnings for [location]?"
- User asks "any weather alerts near me?"
- User asks about specific warnings (tornado, flash flood, winter storm, etc.)
- User wants to know if it's dangerous weather

## Service
URL: `https://mapservices.weather.noaa.gov/eventdriven/rest/services/WWA/watch_warn_adv/MapServer`

## Layer IDs
- Layer 0: Short-duration warnings (Tornado, Severe Thunderstorm, Flash Flood, Special Marine)
- Layer 1: All watches, warnings, and advisories (comprehensive)

## Required Parameters
- `buffer_miles`: **0** (polygon layers)
- `out_fields`: "prod_type,msg_type,phenom,sig,event,onset,ends,expiration,wfo,url"
- For urgent checks: use layer 0
- For comprehensive checks: use layer 1

## Example Call
```
query_noaa_mapserver(
    service_url="https://mapservices.weather.noaa.gov/eventdriven/rest/services/WWA/watch_warn_adv/MapServer",
    layer_id=1,
    latitude=35.47,
    longitude=-97.52,
    buffer_miles=0,
    out_fields="prod_type,msg_type,phenom,sig,event,onset,ends,expiration,wfo,url"
)
```

## Interpreting Results
- `prod_type`: Warning, Watch, Advisory, Statement
- `event`: Human-readable event name (e.g. "Tornado Warning", "Heat Advisory")
- `sig`: W=Warning, A=Watch, Y=Advisory, S=Statement
- `onset`/`ends`: Time window
- Sort by severity: Warnings > Watches > Advisories > Statements

## Shortcut
Use `query_active_alerts(latitude, longitude)` for all WWA at once.
Use `query_current_warnings(latitude, longitude)` for urgent warnings only.
