# GTD Dashboard — Integration / UAT Report

Test date: 2026-12-07. Build: `dev-jinkun`, post schema redesign (Year/Date/ACTIVE_IN). Method: headless Streamlit
instance (`dashboard/app.py`) driven through the Streamlit agent API, separate from the app's normal port, against
the live Neo4j database at `neo4j://127.0.0.1:7687`.

## Results

| ID | Category | Test case | Result | Status |
| --- | --- | --- | --- | --- |
| C-01 | Connectivity | Driver initializes | Persistent Neo4j driver connects on app load with no exception | Pass |
| C-02 | Connectivity | Connectivity test page | `dashboard/connection_test.py` connects and returns 181,691 incidents, matching the validation check | Pass |
| C-03 | Connectivity | Missing config handled | A missing `.env` value raises a clear error, caught and shown via `st.error` instead of crashing | Pass |
| F-01 | Filters | Default year range | From/To sidebar inputs prefill with the available range, 1970-2017 | Pass |
| F-02 | Filters | Region narrows country list | Selecting Region = South Asia limits the country dropdown to its 9 countries and updates totals to 44,974 incidents | Pass |
| F-03 | Filters | Country narrows further | Adding Country = Pakistan scopes totals down to 14,368 incidents | Pass |
| F-04 | Filters | Invalid year range rejected | From 2010 / To 2000 is blocked with "Start year must be earlier than or equal to end year" | Pass |
| F-05 | Filters | Reset filters | "Reset all filters" button restores year range, region, and country to defaults | Pass |
| F-06 | Filters | 1993 gap acknowledged | Including 1993 in the range shows a sidebar warning that the source has no 1993 records | Pass |
| T-01 | Totals | Executive Overview matches DB | Unfiltered totals (181,691 incidents, 205 countries, 12 regions, 47 years) match the loaded dataset exactly | Pass |
| T-02 | Totals | Graph inventory matches live DB | Governance page's hardcoded baseline (242,273 nodes, 1,250,279 relationships, 10 labels, 11 types) matches a live count query | Pass |
| T-03 | Totals | Source-to-DB reconciliation | Incident node count equals the source record count, 100% retention | Pass |
| T-04 | Totals | Monthly totals reconcile to annual | For 2014, all 16,903 incidents have a complete date, so monthly and annual totals agree | Pass |
| T-05 | Totals | Attribution rate matches design doc | Group Attribution KPI reads 54.4% identified, matching `docs/database_design.md` | Pass |
| U-01 | Usability | All 6 pages render | Executive Overview, Temporal Trends, Geographic Analysis, Group Attribution, Casualty Analysis, and Data Governance all render without error | Pass |
| U-02 | Usability | Nested tab content renders | Secondary tabs (Monthly Analysis, Graph Inventory, Regional Comparison, etc.) render correctly | Pass |
| U-03 | Usability | Empty-state handling | A 1993-only year range (no data) shows an informative "no records match" message on every page instead of crashing | Pass |
| U-04 | Usability | CSV export | Every "Download ... CSV" button generates data without error | Pass |
| U-05 | Usability | PDF/PNG report export | "Generate Analytical Report" produces a downloadable PDF and PNG chart | Pass |
| U-06 | Usability | Console free of warnings | No deprecation warnings or tracebacks across the full test pass | Pass |
| U-07 | Usability (accessibility) | Charts/tables have accessible `alt` text | All 21 charts and 9 tables were missing `alt=`; fixed in this pass with dynamic, data-aware alt text (e.g. "Annual recorded incidents, 1970-2017, highest in 2014") | Fixed |

## Summary

- 21 / 21 test cases pass.
- No schema-compatibility issues: the dashboard was already fully migrated to the Year/Date/ACTIVE_IN schema before this UAT pass.
- One gap found and fixed: missing chart/table `alt` text (U-07), added across `app.py`, `temporal.py`, `geographic.py`, `attribution.py`, `casualties.py`, and `governance.py`.
