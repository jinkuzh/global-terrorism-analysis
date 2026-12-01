# GTD Data Cleansing Report

## Results

| Check | Result |
| --- | --- |
| Source incidents | 181691 |
| Source columns | 135 |
| Selected source columns | 28 |
| country_txt: whitespace changes | 0 |
| region_txt: whitespace changes | 0 |
| provstate: whitespace changes | 0 |
| city: whitespace changes | 1 |
| gname: whitespace changes | 1 |
| attacktype1_txt: whitespace changes | 0 |
| targtype1_txt: whitespace changes | 0 |
| weaptype1_txt: whitespace changes | 0 |
| Unique country_txt values | 205 |
| Unique region_txt values | 12 |
| Unique attacktype1_txt values | 9 |
| Unique targtype1_txt values | 22 |
| Unique weaptype1_txt values | 12 |
| Country-to-region mapping conflicts | 0 |
| imonth: unknown zero values | 20 |
| iday: unknown zero values | 891 |
| Complete event dates | 180800 |
| Missing coordinate pairs | 4557 |
| Out-of-range coordinate pairs with both values present | 1 |
| Valid coordinate pairs | 177133 |
| Incidents assigned to an unknown city | 10257 |
| Distinct city keys | 40669 |
| Incidents with an unknown group | 82782 |
| Incidents with a named group | 98909 |
| Distinct named groups | 3536 |
| property: unknown codes converted to null | 21386 |
| claimed: unknown codes converted to null | 1474 |
| doubtterr: unknown codes converted to null | 13784 |
| nkill: missing values retained | 10313 |
| nkill: non-integer values retained for review | 0 |
| nwound: missing values retained | 16311 |
| nwound: non-integer values retained for review | 2 |
| nkillter: missing values retained | 66958 |
| nkillter: non-integer values retained for review | 0 |
| Output incidents | 181691 |
| Output columns | 32 |
| Duplicate event IDs | 0 |
| CSV round-trip ID validation | PASS |

## Data Cleansing Methodology and Implementation

The data cleansing process was designed based on the initial data profiling results, analytical requirements, and the proposed Neo4j database structure. Python and Pandas were used to automate data selection, standardization, missing value handling, and validation while preserving the integrity of the original dataset.

- **Data Selection:** Selected 28 relevant columns from the original 135 columns based on the proposed database design and dashboard requirements. All 181,691 incident records were retained.
- **Text Standardization:** Removed unnecessary leading and trailing whitespace to improve consistency and prevent duplicate entities during database ingestion.
- **Geographical Data Validation:** Verified the consistency of country and region mappings. Retained all 205 geographical classifications, including historical countries and territories, to preserve historical accuracy.
- **Missing City Handling:** Standardized missing and unknown city values using a country-specific identifier to maintain geographical relationships without excluding incident records. Retained the original province field and derived city_provstate and city_key for graph ingestion.
- **Date Transformation:** Converted unknown month and day values into null values and generated a standardized event date for records with complete and valid date information.
- **Coordinate Validation:** Validated latitude and longitude ranges and converted incomplete or out-of-range coordinate pairs to null while retaining the associated incident records. Range checks do not establish location accuracy.
- **Group Identification:** Retained incidents with unidentified groups but standardized their labels to Unknown so the Neo4j loader can omit corresponding Group nodes and relationships.
- **Categorical Data Standardization:** Preserved primary attack, target, and weapon classifications. Derived a shorter weapon label for graph representation while retaining the original description.
- **Special Value Handling:** Converted documented unknown-value codes (-9) in property, claimed, and doubtterr into null values to distinguish missing information from valid categorical values.
- **Numerical Data Integrity:** Preserved original casualty values and missing information without introducing artificial estimates, zero replacements, or rounding. Unusual numerical values were retained for further review.
- **Historical Data Preservation:** Maintained the original historical coverage of the dataset without generating artificial records for missing periods, including 1993.
- **Data Integrity Verification:** Performed automated validation to confirm record retention, event ID uniqueness, geographical consistency, and successful CSV export. All automated cleansing checks passed.

## Automated Data Cleansing Validation

The following checks are recorded after their corresponding automated assertions succeed. These tests verify compliance with the defined cleansing rules; they do not establish factual accuracy or successful Neo4j ingestion.

| Validation Check | Passing Criteria | Result |
| --- | --- | --- |
| Required source columns | All 28 required source columns exist. | PASS |
| Non-empty source dataset | Source dataset contains at least one incident. | PASS |
| Primary key integrity | Event IDs are non-null and unique in the source. | PASS |
| Country code-label mapping | country and country_txt are non-null and map one-to-one. | PASS |
| Region code-label mapping | region and region_txt are non-null and map one-to-one. | PASS |
| Primary attack type code-label mapping | attacktype1 and attacktype1_txt are non-null and map one-to-one. | PASS |
| Primary target type code-label mapping | targtype1 and targtype1_txt are non-null and map one-to-one. | PASS |
| Primary weapon type code-label mapping | weaptype1 and weaptype1_txt are non-null and map one-to-one. | PASS |
| Country-to-region mapping | Each country code maps to only one region code. | PASS |
| Date validity | Incident year is present; all complete dates are valid calendar dates. | PASS |
| City key integrity | City key components contain no reserved delimiter; each key maps to one country. | PASS |
| Special value handling | Property, claimed and doubtterr contain only 0, 1 or null after cleansing. | PASS |
| Binary field validity | Extended, success and suicide contain only 0 or 1, with no nulls. | PASS |
| Casualty value range | All non-null casualty values are non-negative. | PASS |
| Weapon name normalization | Each derived weapon name maps to only one weapon code. | PASS |
| Incident record retention | Output row count and ordered Event IDs exactly match the source. | PASS |
| Geographical code preservation | Country and region code values are unchanged from the source. | PASS |
| Casualty data preservation | Casualty columns exactly match the source, including nulls and non-integer values. | PASS |
| Coordinate pair validity | Rows with complete coordinates after cleansing match the source rows with both coordinates within valid ranges. | PASS |
| CSV round-trip validation | Event IDs read back from the exported CSV exactly match the cleansed dataset. | PASS |

**Validation summary: 20 of 20 checks passed.**

If a mandatory assertion fails, execution stops with an error before a new success report is written. This report describes a successful run only.

## Remaining checks

- Review unusual casualty values against source documentation; no external factual verification was performed.
- Verify the graph load, relationship counts and dashboard map matching after ingestion.

**Automated cleansing checks: PASS**
