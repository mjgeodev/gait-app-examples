---
name: federally_qualified_health_centers
description: Federally qualified health center locations and service context.
keywords: fqhc, federally qualified health center, primary care access, community clinic
---

## Source
- Service URL: https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Federally_Qualified_Health_Centers/FeatureServer/0
- Layer type: Table

## Schema — Exact Field Names
| Field | Type | Description |
|---|---|---|
| NAME | String | Health center name (UPPERCASE) |
| PHONE | String | Phone number |
| Location_1 | String | Address |
| ZIP_CODE | String | ZIP code |
| Hardest_Hit_Fund_Areas | String | HHF designation |
| Scout_Car_Areas | String | Scout car area |
| Detroit_Neighborhoods | String | Numeric neighborhood code |
| City_Council_Districts | String | Council district number (1-7) |
| Counties | String | County |
| Zip_Codes | String | ZIP codes served |

## Valid Health Center Names (use these exact values in WHERE clauses)
- `ADVANTAGE HEALTH CENTERS`
- `ADVANTAGE HEALTH CENTERS BELL CENTER`
- `AMERICAN INDIAN HEALTH & FAMILY SERVICES`
- `AMERICAN INDIAN HEALTH & FAMILY SERVICES OF SE MI`
- `BRUCE DOUGLAS HEALTH CENTER`
- `CHASS`
- `COVENANT COMMUNITY CARE INC`
- `COVENANT COMMUNITY CARE, INC`
- `COVENANT JOY-SOUTHFIELD`
- `DCHC EASTSIDE HEALTH CENTER`
- `DCHC WOODWARD CORRIDOR FAMILY MEDICAL CENTER`
- `DETROIT CENTRAL CITY`
- `DETROIT CENTRAL CITY HEALTH CENTER`
- `HEALTH CENTERS DETROIT FOUNDATION, INC`
- `MOROSS HEALTH CENTER`
- `NEWTON HEALTH CENTER`
- `NOLAN FAMILY HEALTH CENTER`
- `OSCAR PASKAL HEALTH CENTER`
- `THE CHILDREN'S DENTAL CENTER`
- `THE WELLNESS PLAN-EAST AREA HEALTH CENTER`
- `THE WELLNESS PLAN-GATEWAY HEALTH CENTER`

## Valid City Council Districts
`1`, `2`, `3`, `4`, `5`, `6`, `7`

**Example WHERE**: `City_Council_Districts='5'`
**Example WHERE**: `ZIP_CODE='48210'`

## Neighborhood Code Reference
The `Detroit_Neighborhoods` field uses **numeric codes**, not names:
| Code | Center(s) at this code |
|---|---|
| 3 | Oscar Paskal Health Center |
| 7 | Moross Health Center |
| 21 | Covenant Joy-Southfield |
| 28 | DCHC Eastside Health Center |
| 31 | Advantage Health Centers Bell Center |
| 35 | CHASS |
| 36 | American Indian Health & Family Services, Bruce Douglas |
| 79 | Health Centers Detroit Foundation |
| 84 | Covenant Community Care |
| 97 | Detroit Central City Health Center |
| 102 | Nolan Family Health Center |
| 113 | Advantage Health Centers |
| 118 | Newton Health Center |
| 119 | Advantage Health Centers |
| 144 | Detroit Central City, DCHC Woodward, Advantage, Children's Dental |
| 147 | The Wellness Plan-Gateway |
| 199 | Advantage, Wellness Plan-East Area |

**NOTE**: These are opaque numeric codes — do NOT use neighborhood names in WHERE clauses for this dataset. Use `City_Council_Districts` or `ZIP_CODE` for geographic filtering.

## Data Scope
- No named neighborhood field — use City_Council_Districts or ZIP_CODE for geographic queries
- Names are UPPERCASE — use `NAME='CHASS'` not `NAME='Chass'`

## Use This Skill For
- Primary care access planning
- Council district level access conversations
- Community clinic strategy and outreach

## Common Policy Questions
- Which districts appear under-served by FQHC coverage?
- How should FQHC expansion align with burden indicators?
- Where can partnerships improve near-term access?
