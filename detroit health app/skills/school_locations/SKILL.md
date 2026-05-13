---
name: school_locations
description: Primary and secondary school locations, types, grade levels, and operational status in Detroit.
keywords: school, education, LEA, PSA, nonpublic, charter, academy, elementary, middle, high school, grade levels
---

## Source
- Service URL: https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Primary_and_Secondary_Schools/FeatureServer/0
- Layer type: Feature layer (point)
- Record count: ~203
- Geographic scope: City of Detroit (physical locations within city boundaries only)

## Schema — Exact Field Names
| Field | Type | Description |
|---|---|---|
| ENTITY_NAME | String | Official/legal name of the school |
| ADDRESS | String | Mailing address |
| ZIP_CODE | String | ZIP code |
| ZIP_FOUR | String | ZIP+4 extension |
| GRADE_LEVELS | String | Grades offered (e.g. "KG,1,2,3,4,5") |
| EDUCATIONAL_SETTINGS | String | Comma-separated settings (GenEd, SpecEd, Alt, PK, SuppVirt, etc.) |
| ENTITY_CODE | String | EEM identification code |
| ENTITY_ID | String | MDE agreement number |
| ENTITY_TYPE | String | Specific entity type |
| ENTITY_TYPE_GROUP | String | Broad type (always "School") |
| ENTITY_TYPE_CATEGORY | String | Category classification |
| ENTITY_STATUS | String | Open/closed status |
| RELIGIOUS_ORIENTATION | String | Religious affiliation (if any) |
| LOCAL_SCHOOL_DISTRICT | String | Geographic LEA district name |
| ADDRESS_ID | String | Detroit geocoded address ID |
| PARCEL_ID | String | Property parcel number |

## Valid ENTITY_TYPE Values
- `LEA School` — Local Educational Agency school (traditional public)
- `PSA School` — Public School Academy (charter)
- `Nonpublic School` — Private/religious school

## Valid ENTITY_TYPE_CATEGORY Values
- `LEA` — Local Educational Agency
- `PSA` — Public School Academy
- `Nonpublic` — Private/religious

## Valid ENTITY_STATUS Values
- `Open-Active`

## Valid LOCAL_SCHOOL_DISTRICT Values
- `Detroit Public Schools Community District`
- `Detroit City School District`
- `Hamtramck, School District of the City of`
- NULL (for LEA schools that ARE the district)

## Common ZIP Codes
48201, 48202, 48203, 48204, 48205, 48207, 48209, 48210, 48211, 48212,
48213, 48214, 48217, 48219, 48221, 48224, 48226, 48227, 48228, 48235, 48238

## EDUCATIONAL_SETTINGS Components
Settings are comma-separated combinations of:
- `GenEd` — General Education
- `SpecEd` — Special Education
- `Alt` — Alternative Education
- `PK` — Pre-Kindergarten
- `SuppVirt` — Supplemental Virtual
- `FTVirtual` — Full-Time Virtual
- `PCE` — Post-secondary/Continuing Education
- `AdultEd` — Adult Education
- `SchlChoice` — School of Choice
- `Negl` — Neglected/Delinquent
- `BSAS` — Before/After School
- `OSTime` — Out-of-School Time
- `Tuit` — Tuition
- `HealthCtr` — Health Center

## Query Patterns

**Count schools by type:**
```
where=1=1&out_fields=ENTITY_TYPE_CATEGORY&order_by=ENTITY_TYPE_CATEGORY
```

**Find charter schools (PSA) in a ZIP code:**
```
where=ENTITY_TYPE_CATEGORY='PSA' AND ZIP_CODE='48210'
```

**Search by name:**
```
where=ENTITY_NAME LIKE '%Academy%'
```

**Schools offering special education:**
```
where=EDUCATIONAL_SETTINGS LIKE '%SpecEd%'
```

**All nonpublic (private/religious) schools:**
```
where=ENTITY_TYPE='Nonpublic School'
```

## Notes
- All records are currently `Open-Active`; historical closed schools may appear in future data updates.
- `ENTITY_TYPE_GROUP` is always "School" — not useful for filtering.
- `LOCAL_SCHOOL_DISTRICT` is NULL for LEA schools that are themselves the district entity.
- This dataset covers schools with physical locations inside Detroit city limits only.
- For school health centers, use the `school_based_health_centers` tool instead.
- For school water testing, use the `school_water_testing` tool instead.
