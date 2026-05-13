---
name: medically_underserved_areas
description: Population context for medically underserved areas in Detroit.
keywords: medically underserved, access gap, underserved population, service area, equity
---

## Source
- Service URL: https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Medically_Underserved_Areas_Population/FeatureServer/0
- Layer type: Feature layer (polygon)

## Schema — Exact Field Names
| Field | Type | Description |
|---|---|---|
| namelsad_10 | String | Census tract name (e.g., "Census Tract 5357") |
| muap | String | Designation type |
| muap_index | Single | Underserved index score (higher = more underserved) |
| srvc_area | String | Service area name |
| tractce_10 | Integer | Census tract FIPS code |
| geoid_10 | Single | Full GEOID |
| intptlat_10 | Single | Latitude centroid |
| intptlon_10 | Single | Longitude centroid |

## Valid Service Area Names (use these exact values in WHERE clauses)
- `Airport/Conner Service Area`
- `Chene Service Area`
- `Dearborn Service Area`
- `Eastside Service Area`
- `Harmony Village/Grandmont/Cerveny Service Area`
- `Low Inc - Brightmoor / Cody`
- `Low Inc - Western Detroit`
- `Mackenzie/ Brooks Service Area`
- `Northeast Detroit Service Area`
- `Pershing/Nolan/State Fair/Davison Service Area`
- `Southwest Detroit Service Area`
- `Tireman/Chadsey Service Area`
- `Wayne Service Area`

## Valid MUAP Designation Types
- `Medically Underserved Area`
- `Medically Underserved Population`

**Example WHERE**: `srvc_area='Southwest Detroit Service Area'`
**Example WHERE**: `muap_index > 55`

## Neighborhood Mapping Guide
When users ask about a **neighborhood**, map to the closest `srvc_area`:
| Common Neighborhood Name | Query srvc_area |
|---|---|
| Brightmoor, Cody | `Low Inc - Brightmoor / Cody` |
| Western Detroit, Warrendale | `Low Inc - Western Detroit` |
| Southwest Detroit, Mexicantown | `Southwest Detroit Service Area` |
| Northeast Detroit, Conant Gardens | `Northeast Detroit Service Area` |
| Eastside, East English Village | `Eastside Service Area` |
| Dearborn border area | `Dearborn Service Area` |
| Airport area, Conner Creek | `Airport/Conner Service Area` |
| Grandmont, Rosedale Park | `Harmony Village/Grandmont/Cerveny Service Area` |
| Mackenzie, Brooks | `Mackenzie/ Brooks Service Area` |
| Tireman, Chadsey | `Tireman/Chadsey Service Area` |
| Pershing, State Fair, Davison | `Pershing/Nolan/State Fair/Davison Service Area` |
| Midtown, Wayne State area | `Wayne Service Area` |

## Data Scope
- Census tract level polygons — NO individual address or point data
- There is NO `city`, `neighborhood`, `district`, or `zip` field
- Use `srvc_area` for geographic filtering

## Use This Skill For
- Identifying neighborhoods with service access burden
- Aligning care infrastructure with population need
- Targeting policy investments for health equity

## Common Policy Questions
- Which areas show the largest access gaps?
- How should resources be prioritized by underserved burden?
- Where should new care partnerships be considered first?
