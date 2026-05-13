---
name: school_based_health_centers
description: School-based health center availability and access points.
keywords: school health, youth access, school clinic, student care, preventive care
---

## Source
- Service URL: https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/School_Based_Health_Centers/FeatureServer/0
- Layer type: Feature layer (point)

## Schema — Exact Field Names
| Field | Type | Description |
|---|---|---|
| Site_Name | String | School/center name |
| Sponsoring_Organization | String | Operating organization |
| Center_Type | String | Type of center |
| Network_Hub_Site | String | Network hub designation |
| Address | String | Street address |
| Address_Two | String | Suite/floor |
| City | String | City (always "Detroit") |
| Phone | String | Phone number |
| Primary_Contact | String | Contact person |
| State_Funded | String | State funding status |

## Valid Center_Type Values
- `School-Based`
- `School-Linked`
- `School Wellness Program`
- `Health Education Program`

**Example WHERE**: `Center_Type='School-Based'`

## Valid Site Names (26 centers)
- `Arab-American and Chaldean Council (ACC)`
- `Bunche Elementary/Middle School`
- `Central/Durfee SBHC`
- `Cornerstone-Nevada Campus`
- `Covenant House`
- `Denby High School`
- `Detroit Academy of Arts and Sciences`
- `Detroit Edison Public School Academy`
- `Earhart Elementary/Middle School`
- `East English Village Preparatory Academy`
- `Gee White Academy`
- `Healthy Teens Community Care Center`
- `Henry Ford High School Health Center`
- `Highland Park High School`
- `Hutchinson-Howe Elementary School`
- `King Martin Luther High School`
- `Marcus Garvey Academy`
- `Mayberry Elementary School`
- `Mumford High School Health Center`
- `Munger Elementary Middle School`
- `Newton Health Center`
- `Nolan Prepatory School of Excellence School Based Health Center`
- `Osborn Academies`
- `University Prep Science/Math Elementary`
- `Western International High School`
- `Youthville Community Health Center`

## Data Scope
- Point locations in Detroit — all City="Detroit"
- There is NO `neighborhood`, `tract`, `district`, or `zip` field
- To find centers near a neighborhood, use Address field or query all and match spatially

## Use This Skill For
- Youth access coverage reviews
- Identifying school-based service gaps
- Planning where student health access can be expanded

## Common Policy Questions
- Are school-based centers distributed where student need is highest?
- Which center types provide the broadest services?
- What expansion options should City Council evaluate?
