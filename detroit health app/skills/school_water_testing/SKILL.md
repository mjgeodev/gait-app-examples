---
name: school_water_testing
description: Charter and private school water testing status and remediation context.
keywords: water testing, lead, school environment, environmental risk, remediation
---

## Source
- Service URL: https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Charter_and_EEA_Schools_Water_Testing_Results/FeatureServer/0
- Layer type: Table

## Schema — Exact Field Names
| Field | Type | Description |
|---|---|---|
| school_name | String | School name |
| status | String | Testing result status |
| url | String | Link to detailed results |
| fix_plan_status | String | Remediation plan status |
| fix_plan_url | String | Link to fix plan details |

## Valid status Values
- `Acceptable` — Water test passed
- `Elevated` — Water test showed elevated levels (action needed)
- `Did not participate` — School did not participate in testing

**Example WHERE**: `status='Elevated'`
**Example WHERE**: `status='Did not participate'`

## Data Scope
- 95 charter and private schools tested
- **Citywide list** — there is NO neighborhood, tract, district, or zip field
- To find schools in a specific area, search by school_name using LIKE operator
- Example: `school_name LIKE '%Cesar Chavez%'`

## Use This Skill For
- School environmental safety briefings
- Tracking unresolved fix plans and status
- Targeting environmental-health interventions

## Common Policy Questions
- Which schools show unresolved water testing concerns?
- What remediation backlog signals should leadership monitor?
- Where should follow-up oversight resources be directed?
