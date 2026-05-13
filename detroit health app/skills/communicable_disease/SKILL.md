---
name: communicable_disease
description: Confirmed communicable disease counts by quarter for Detroit.
keywords: communicable disease, infection trend, quarterly trend, outbreak risk
---

## Source
- Service URL: https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Confirmed_Communicable_Disease_Data_by_Quarter_for_Detroit/FeatureServer/0
- Layer type: Table

## Schema — Exact Field Names
| Field | Type | Description |
|---|---|---|
| Disease | String | Disease name |
| F10_1_17_12_31_17 | Integer | Q4 2017 count (Oct–Dec 2017) |
| F1_1_18_3_31_18 | Integer | Q1 2018 count (Jan–Mar 2018) |
| F4_1_18_6_30_18 | Integer | Q2 2018 count (Apr–Jun 2018) |
| F7_1_18_9_30_18 | Integer | Q3 2018 count (Jul–Sep 2018) |
| F10_1_18_12_31_18 | Integer | Q4 2018 count (Oct–Dec 2018) |
| Total | Integer | Total across all quarters |
| F5_Quarter_Average | Double | 5-quarter rolling average |

## Valid Disease Values (use these exact values in WHERE clauses)
- `Animal Bite*`
- `CP-CRE`
- `Campylobacter`
- `Chickenpox (Varicella)`
- `Chlamydia (Genital)**`
- `Cryptosporidiosis`
- `Cyclosporiasis`
- `Flu Like Disease`
- `Giardiasis`
- `Gonorrhea**`
- `Guillain-Barre Syndrome`
- `H. influenzae Disease - Inv.`
- `Hepatitis A`
- `Hepatitis B, Acute`
- `Hepatitis B, Chronic`
- `Hepatitis C, Acute`
- `Hepatitis C, Chronic`
- `Histoplasmosis`
- `Influenza`
- `Kawasaki`
- `Legionellosis`
- `Listeriosis`
- `Lyme Disease`
- `Measles`
- `Meningitis - Aseptic`
- `Meningitis - Bacterial Other`
- `Meningococcal Disease`
- `Mumps`
- `Pertussis`
- `Rabies Animal`
- `Rubella`
- `Salmonellosis`
- `Shiga toxin-producing Escherichia coli`
- `Shigellosis`
- `Shingles`
- `Streptoccocus pneumoniae, Drug Resistant`
- `Streptococcal Dis, Inv, Grp A`
- `Streptococcus pneumoniae, Inv`
- `Syphilis - Congenital**`
- `Syphilis - Primary**`
- `Syphilis - Secondary**`
- `Tetanus`
- `Tuberculosis`
- `Typhoid Fever`
- `VISA`
- `West Nile Virus`

**Example WHERE**: `Disease='Influenza'`
**Example WHERE**: `Total > 100`

## CRITICAL Data Scope
- **Citywide aggregate ONLY** — there is NO tract, neighborhood, district, or area field
- Do NOT attempt to filter by geography — this data has no geographic dimension
- Quarterly trend data covers Q4 2017 through Q4 2018

## Use This Skill For
- Trend analysis of disease burden over time
- Early warning framing for public health response
- Priority setting for prevention campaigns

## Common Policy Questions
- Which diseases show accelerating recent trends?
- Where should communication and prevention campaigns focus next?
- What data should be monitored monthly vs quarterly?
