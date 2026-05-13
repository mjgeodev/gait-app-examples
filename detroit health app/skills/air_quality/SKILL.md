---
name: air_quality
description: Air quality station readings and monitor context for Detroit.
keywords: air quality, pm, ozone, particulate, monitor, station, environmental health
---

## Source
- Service URL: https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/bseed_air_quality_station_readings/FeatureServer
- Default query layer in app tool: table layer 1 (readings)

## Schema — Exact Field Names
| Field | Type | Description |
|---|---|---|
| station_name | String | Monitor location name |
| station_id | Integer | Numeric station identifier |
| measured_at | Date | Timestamp of reading |
| aqi_date | Date | AQI reporting date |
| pm25_measured_value | Double | PM2.5 raw reading |
| pm25_daily_avg | Double | PM2.5 daily average |
| pm25_aqi | Integer | PM2.5 AQI score |
| pm25_aqi_level_of_concern | String | PM2.5 concern level |
| pm10_measured_value | Double | PM10 raw reading |
| pm10_daily_avg | Double | PM10 daily average |
| pm10_aqi | Integer | PM10 AQI score |
| pm10_aqi_level_of_concern | String | PM10 concern level |
| wind_speed | Double | Wind speed |
| wind_direction | Double | Wind direction degrees |
| temperature | Double | Temperature |

## Valid Station Names (use these exact values in WHERE clauses)
- `Chandler Park Service Yard`
- `Crowell Recreation Center`
- `DPD 11th Precinct`
- `DPD 12th Precinct`
- `DPD 6th Precinct`
- `DPD Harbor Master`
- `Joseph Walker Williams Recreation Center`

**Example WHERE**: `station_name='DPD 6th Precinct'`

## Data Scope
- Citywide point monitors — NO neighborhood, tract, or district field
- To answer "what is the air quality in [neighborhood]?" — query by station_name closest to that area
- There is NO `neighborhood`, `tract`, `district`, or `city` field

## Use This Skill For
- Current and recent air quality readings
- Comparing environmental burden across monitor sites
- Framing environmental risk context for policy decisions

## Common Policy Questions
- Are there concerning air quality trends near specific monitors?
- Which station readings indicate priority intervention areas?
- What should Council track monthly to evaluate mitigation progress?
