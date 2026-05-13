---
name: hospitalization_diagnoses
description: Leading diagnoses and rates for Detroit hospitalizations.
keywords: hospitalization, diagnosis, burden, rate, chronic disease, admissions
---

## Source
- Service URL: https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/Number_and_Rate_of_Leading_Diagnoses_for_Hospitalizations/FeatureServer/0
- Layer type: Table

## Schema — Exact Field Names
| Field | Type | Description |
|---|---|---|
| Principal_Diagnosis | String | Diagnosis category name |
| Number_of_Hospitalizations | Integer | Total count of hospitalizations |
| Percent_of_Hospitalizations | Double | Percentage of all hospitalizations |
| Hospitalization_Rate | Double | Rate per 10,000 population |
| Average_Number_of_Days_in_Hospi | Double | Average length of stay (days) |

## Valid Principal_Diagnosis Values (use these exact values in WHERE clauses)
- `All Hospitalizations`
- `Heart Diseases`
- `Newborns and Neonates (Less than 7 days)`
- `Injury and Poisoning`
- `Females with Deliveries`
- `Septicemia`
- `Diabetes Mellitus`
- `Chronic Obstructive Pulmonary Disease & Bronchiectasis`
- `Cerebrovascular Diseases`
- `Hypertension, excl. Hypertensive Heart Disease`
- `Cancer (Malignant Neoplasms)`
- `Mood (affective) Disorders`
- `Renal Failure`
- `Pneumonia`
- `Asthma`
- `Arthropathies`
- `Anaemias`
- `Schizophrenia, Schizotypal & Delusional Disorders`
- `Diseases of the Skin and Subcutaneous Tissue`
- `Neoplasms, Benign and Unspecified Nature`
- `All Infectious & Parasitic Diseases Except Septicemia`
- `All Other Hospitalization Conditions`

**Example WHERE**: `Principal_Diagnosis='Heart Diseases'`
**Example order_by**: `Number_of_Hospitalizations DESC`

## CRITICAL Data Scope
- **Citywide aggregate ONLY** — there is NO tract, neighborhood, district, zip, or area field
- Do NOT attempt to filter by geography — this data has no geographic dimension
- To discuss hospitalizations in a specific area, use this citywide data and cross-reference with medically_underserved or fqhc datasets

## Use This Skill For
- Burden-of-disease briefings
- Ranking top hospitalization drivers
- Tracking potential prevention priorities

## Common Policy Questions
- What diagnoses drive the highest hospitalization burden?
- Which trends imply preventable cost pressure?
- What prevention strategies should be prioritized in budget cycles?
