
# GTD Analytics
## Installation and User Guide

**Course:** DAMG 7250 — Big Data Governance and Architecture  
**University:** Northeastern University  
**Project:** Global Terrorism Analysis  
**Version:** 1.1
**Date:** December 2026

---

## 1. Introduction

GTD Analytics is an interactive business intelligence
application designed to analyze historical information
from the Global Terrorism Database (GTD).

The application integrates a Neo4j graph database,
Python-based analytical queries, interactive Plotly
visualizations, and a Streamlit user interface.

The dashboard supports historical research, geographical
analysis, attribution coverage analysis, reported human
impact analysis, and data quality assessment.

Users can explore historical information through
interactive filters, browse historical reference records, and
generate downloadable analytical reports without writing Cypher queries.

---

## 2. System Requirements

### 2.1 Required Software

| Software | Purpose |
|---|---|
| Python | Application execution and data processing |
| Git | Project repository access |
| Neo4j Desktop | Local graph database management |
| Web browser | Dashboard access |
| VS Code | Optional code editor |

### 2.2 Python Libraries

The project uses the following libraries:

| Library | Purpose |
|---|---|
| pandas | Data processing |
| neo4j | Graph database connectivity |
| python-dotenv | Environment configuration |
| streamlit | Interactive dashboard |
| plotly | Interactive visualizations |
| matplotlib | Static chart generation |
| reportlab | PDF report generation |
| pytest | Automated testing |
| kaggle | Optional dataset retrieval |

All required Python dependencies are specified in
requirements.txt.

### 2.3 Development Environment

The dashboard was developed and initially tested using:

- Windows 11
- Python 3.14.10
- Neo4j Desktop 2.3.1
- Neo4j Server 2026.10.2
- Streamlit 1.68.0
- Plotly 7.2.0

Other environments may require compatibility testing.

An internet connection is required for initial
software installation and dataset retrieval.

No external map API key or paid BI subscription
is required.

---

## 3. Project Architecture

The application follows the data flow below:

Raw GTD CSV
    |
    v
Data Profiling
    |
    v
Data Cleansing and Validation
    |
    v
Neo4j Graph Database
    |
    v
Python Analytical Queries
    |
    v
Streamlit Dashboard
    |
    v
Interactive Charts and Report Exports

### 3.1 Project Directory

```text
global-terrorism-analysis/
|
|-- data/
|   |-- raw/
|   |-- clean/
|
|-- docs/
|   |-- profiling_report.md
|   |-- cleansing_report.md
|   |-- database_design.md
|   |-- dashboard_user_guide.md
|   |-- dashboard_uat_report.md
|
|-- scripts/
|   |-- profile_gtd.py
|   |-- clean_gtd.py
|   |-- load_neo4j.py
|
|-- dashboard/
|   |-- app.py
|   |-- connection.py
|   |-- queries.py
|   |-- filters.py
|   |-- styles.py
|   |-- visualizations.py
|   |-- temporal.py
|   |-- geographic.py
|   |-- attribution.py
|   |-- casualties.py
|   |-- governance.py
|   |-- incident_search.py
|   |-- exports.py
|
|-- tests/
|-- .env.example
|-- requirements.txt
|-- README.md
```

The local .env file and Python virtual environment
are created during installation.

Raw and cleansed datasets are not included in the
GitHub repository.

---

## 4. Installation Guide

### Step 1 — Clone the Repository

Ensure that you have access to the project repository.

Open a terminal and execute:

```bash
git clone https://github.com/jinkuzh/global-terrorism-analysis.git
cd global-terrorism-analysis
```

Use the repository revision containing the completed
dashboard and revised database design.

All subsequent commands should be executed from
the project root directory.

### Step 2 — Create a Virtual Environment

For Windows PowerShell:

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell prevents script execution, run:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
```

Then activate the environment again.

For macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3 — Install Dependencies

```bash
python -m pip install -r requirements.txt
```

Verify dependency compatibility:

```bash
python -m pip check
```

Expected result:

```text
No broken requirements found.
```

### Step 4 — Download the Dataset

Download the Global Terrorism Database from:

https://www.kaggle.com/datasets/START-UMD/gtd

Extract the downloaded archive and place the
original CSV file in:

```text
data/raw/globalterrorismdb_0718dist.csv
```

Ensure that the filename matches the expected
input filename.

### Step 5 — Execute Data Profiling

```bash
python scripts/profile_gtd.py
```

This step generates the data profiling report:

```text
docs/profiling_report.md
```

Data profiling evaluates source structure,
missing information, uniqueness, and other
data quality characteristics.

This step is optional if the existing profiling
report is sufficient for the user's purpose.

### Step 6 — Execute Data Cleansing

```bash
python scripts/clean_gtd.py
```

The cleansing process generates:

```text
data/clean/gtd_cleaned.csv
docs/cleansing_report.md
```

The expected cleansed dataset contains:

| Measurement | Expected Value |
|---|---:|
| Original records | 181,691 |
| Preserved records | 181,691 |
| Source columns | 135 |
| Selected source columns | 28 |
| Derived columns | 4 |
| Final cleansed columns | 32 |
| Record retention | 100% |

Review the cleansing validation results before
proceeding to database loading.

---

## 5. Neo4j Database Configuration

### Step 1 — Install Neo4j Desktop

Download Neo4j Desktop from:

https://neo4j.com/download/

Complete the installation and open Neo4j Desktop.

### Step 2 — Create a Local Instance

Create a new local Neo4j instance.

Suggested instance name:

```text
GTD Analysis
```

Configure the Neo4j password and start the instance.

Create a new database. Suggested name:

```text
gtd
```

The development environment uses the revised
Neo4j graph schema.

Use a fresh database when installing the
revised graph model.

### Step 3 — Configure Environment Variables

Create a local .env file using .env.example.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS or Linux:

```bash
cp .env.example .env
```

Open the .env file and configure the following:

```text
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=YOUR_LOCAL_PASSWORD
NEO4J_DATABASE=gtd
```

Replace YOUR_LOCAL_PASSWORD with the password
configured in Neo4j Desktop.

If the local Neo4j instance uses a different
port, username, or database name, update the corresponding values.
For example, an existing database named `neo4j` can be used by setting
`NEO4J_DATABASE=neo4j`. The database name must match the loaded graph.

IMPORTANT:

Do not upload the .env file to GitHub.
Database passwords must remain local to each user.

### Step 4 — Load the Database

Ensure that Neo4j is running and the target
database is available.

Execute:

```bash
python scripts/load_neo4j.py --verify
```

This command loads the cleansed data into Neo4j
and executes the built-in verification checks. If the current GTD graph
is already loaded, skip this loading step and use `--verify-only` below.

### Step 5 — Verify Database Structure

The revised graph has the following expected
inventory for the complete dataset:

| Component | Expected Count |
|---|---:|
| Incident nodes | 181,691 |
| Total nodes | 242,273 |
| Total relationships | 1,250,279 |
| Node labels | 10 |
| Relationship types | 11 |
| Year nodes | 47 |
| Date nodes | 16,070 |

To verify an existing database without
reloading its contents, execute:

```bash
python scripts/load_neo4j.py --verify-only
```

---

## 6. Automated Backend Testing

Run the automated test suite:

```bash
python -m pytest tests/ -v -rs
```

The final merged version was tested on Windows using two executions:

| Test Category | Passed |
|---|---:|
| Data cleansing tests | 20/20 |
| Neo4j integration tests | 36/36 |
| Total tests | 56/56 |

The initial combined execution passed all 36 Neo4j tests but encountered
20 cleansing setup errors caused by a pandas `MemoryError`. The cleansing
module was then rerun separately and all 20 tests passed in 3.87 seconds.
The 56/56 result therefore represents the combined successful results of
both executions, not a single uninterrupted test run.

If memory is limited, stop Streamlit and close unnecessary applications.
The cleansing tests can be run separately with Neo4j stopped:

```bash
python -m pytest tests/test_clean_gtd.py -v -rs
```

Restart Neo4j and run the integration tests against the loaded graph:

```bash
python -m pytest tests/test_load_neo4j.py -v -rs
```

Actual results and execution time may vary. Backend tests do not replace
manual dashboard acceptance testing. The original UAT report describes the
previous six-page dashboard and is retained as historical evidence.

---

## 7. Launching the Dashboard

Ensure that:

1. Neo4j Desktop is running.
2. The database named in NEO4J_DATABASE is available.
3. The Python virtual environment is active.
4. The .env file contains valid credentials.

Execute:

```bash
python -m streamlit run dashboard/app.py --server.address 127.0.0.1
```

Open the following address in a web browser:

```text
http://127.0.0.1:8501
```

If Streamlit selects a different port, use the
local URL displayed in the terminal.

The Executive Overview page is displayed
when the application starts.

---

## 8. User Guide

### 8.1 Dashboard Navigation

The sidebar provides seven dashboard sections:

1. Executive Overview
2. Temporal Trends
3. Geographic Analysis
4. Group Attribution
5. Casualty Analysis
6. Data Governance
7. Incident Search

Select any section to access its analytical
visualizations and supporting information.

### 8.2 Global Filters

The sidebar provides the following filters:

| Filter | Description |
|---|---|
| From Year | Beginning of the analysis period |
| To Year | End of the analysis period |
| Region | Geographical region selection |
| Country | Country or territory selection |
| Reset Filters | Restore default selections |

The supported historical period is 1970–2017.

The beginning year must not exceed the ending year.

Country options are dependent on the selected
geographical region.

Selected filters are applied to the six analytical pages.
Incident Search uses independent optional search filters instead.

The graph inventory in Data Governance represents
the entire database and is not restricted by
the global analytical filters.

### 8.3 Executive Overview

Provides a high-level summary of the selected
historical records.

Key functionality:

- Total recorded incidents
- Countries and territories represented
- Geographical regions represented
- Years represented
- Historical incident trends
- Regional distribution
- Information completeness
- Primary weapon category distribution (historical aggregate)
- Dynamic annual findings and reporting limitations
- Event ID reference lookup

Use this page to understand the overall
analytical scope before exploring individual
research areas.

### 8.4 Temporal Trends

Provides historical time-series analysis.

Available analytical views:

- Annual Trends
- Monthly Analysis
- Regional Comparison

Users can examine changes in historical record
frequency and compare annual and monthly
distributions.

Monthly analysis uses records containing
complete calendar dates.

The missing source year of 1993 is preserved
as unavailable information.

The Annual Trends tab includes Dynamic Key Findings for the largest
absolute year-over-year increase and decrease. When no single country
is selected, users can enable Show country contributions and choose an
annual change to examine. Country changes are reconciled with the
net annual change, and the full comparison is downloadable as CSV.
These comparisons describe recorded changes, not their causes.

### 8.5 Geographic Analysis

Provides aggregated geographical analysis.

Available analytical views:

- World Map
- Country Comparison
- Regional Comparison

Enable the interactive world map using the
map display toggle.

Use the mouse to navigate the visualization,
zoom, and inspect available country-level
information.

Historical geographical classifications may
not correspond exactly to modern national
boundaries.

### 8.6 Group Attribution

Provides analysis of recorded attribution
and information completeness.

Available analytical views:

- Attribution Overview
- Historical Trends
- Regional Comparison

Key measurements:

- Identified attribution
- Unknown attribution
- Attribution coverage rate
- Historical attribution coverage
- Regional attribution completeness
- Alphabetical, searchable Known Group Directory
- Distinct attribution labels and their record counts
- Shares of identified records and all records
- Attribution diversity and reporting coverage

The group directory supports CSV export. Group labels do not represent
a count of individual attackers.

Recorded attribution represents information
available in the source dataset and does not
independently establish responsibility.

### 8.7 Casualty Analysis

Provides aggregated historical human impact
analysis.

Available analytical views:

- Historical Impact
- Regional Comparison
- Reporting Quality

Key measurements:

- Reported fatalities
- Reported injuries
- Known-value averages
- Annual and regional aggregate measurements
- Casualty reporting completeness

Unknown casualty values are preserved as
missing information rather than zero.

### 8.8 Data Governance

Provides information about data quality,
technical architecture, and validation.

Available analytical views:

- Data Completeness
- Graph Inventory
- Data Lineage & Metadata
- Validation & Limitations

Users can review:

- Information availability
- Live graph inventory
- Source-to-database record reconciliation
- Data transformation stages
- Selected technical metadata
- Previously recorded validation results
- Supporting documentation
- Known data limitations

Recorded backend test results are historical
validation evidence and are not automatically
rerun when the dashboard is opened.

### 8.9 Incident Search

This page provides a historical reference browser with independent,
optional search controls. Users may leave any field empty to include
all available values. Multiple values within one field are combined
using OR; conditions across different fields are combined using AND.

Select the desired search scope and press Search Records to apply it.
Country options depend on the selected region; selecting a country
also enables the city selector. Reset Filters restores the default scope.
The matching-record count, displayed table, and classification summaries
reflect the submitted search. Use Previous, Next, or the page number
control to navigate results (25 records per page). Download Current Page
(CSV) exports the displayed page only.

The reference table presents historical metadata and broad primary
classifications. Original narratives and exact attack details are not
included. Aggregate summaries omit categories with fewer than 20 records;
this threshold does not affect the reference-table count.

---

## 9. Report and Chart Exports

### 9.1 PDF Reports

Navigate to the Export Analysis section at
the bottom of one of the six analytical pages. Incident Search provides
CSV export rather than PDF or PNG report generation.

1. Configure the desired global filters.
2. Select Generate PDF Report & Chart.
3. Wait for report generation to finish.
4. Select Download PDF Report.

The generated report contains:

- Report title and generation date
- Selected analytical filters
- Summary measurements
- Key findings
- Representative analytical visualization
- Supporting analytical table
- Data limitations
- Dataset source information

Reports reflect the current page and global
filters rather than reproducing every
individual dashboard chart. The existing report templates do not include
all newly added analytical sections.

### 9.2 High-Resolution Chart Export

After generating an analytical report,
select Download Chart (PNG).

The generated chart uses:

- PNG file format
- 300 DPI resolution
- White background
- Analytical title and axis labels
- Historical source information

Individual interactive Plotly charts may
also support image downloads through their
chart toolbar.

### 9.3 CSV Data Export

CSV export functionality is provided for
additional numerical analysis.

Most CSV files contain aggregated analytical data rather than formatted
visualizations. Incident Search provides a current-page reference CSV.

---

## 10. Performance Optimization

The application uses a persistent Neo4j
driver and analytical query caching to
reduce repeated database requests.

### 10.1 Connection Pooling

The Neo4j driver is reused across
Streamlit application reruns.

This reduces repeated connection
initialization overhead.

### 10.2 Analytical Query Caching

Identical analytical queries and filter
parameters can reuse previously retrieved
results.

Cache configuration:

- Expiration: 300 seconds
- Maximum entries: 256

Different filter selections receive
separate cached results.

Restart the Streamlit application after
rebuilding or replacing the database to
avoid displaying outdated cached information.

### 10.3 On-Demand Report Generation

PDF reports and static charts are generated
only when requested by the user.

This avoids unnecessary report generation
during normal dashboard navigation.

---

## 11. Offline Operation

The application uses a locally hosted
Neo4j graph database.

After the required software, libraries, and
dataset have been installed, core analytical
functions are designed for local operation.

The interactive Plotly world map may depend
on externally hosted geographical resources.

If the world map is unavailable, use the
country and regional charts and tables.

No external map API key is required.

---

## 12. Troubleshooting

### Issue 1 — Python Command Not Recognized

Verify that Python is installed and
available in the system PATH.

```bash
python --version
```

### Issue 2 — Missing Python Library

Activate the virtual environment and reinstall
the required dependencies.

```bash
python -m pip install -r requirements.txt
```

### Issue 3 — Neo4j Connection Failure

Verify that:

- Neo4j Desktop is running.
- The local database is available.
- The connection URI is correct.
- The username and password are correct.
- NEO4J_DATABASE identifies the correct database.

Restart Streamlit after correcting the settings.

### Issue 4 — Empty Database

Verify that the cleansed CSV file exists.

Load and verify the database using:

```bash
python scripts/load_neo4j.py --verify
```

### Issue 5 — No Matching Analytical Records

Review the selected year range, region,
and country.

Use Reset Filters to restore the default
analytical scope.

Remember that 1993 is unavailable in
the source dataset.

### Issue 6 — World Map Not Displayed

Verify the internet connection and browser
access to geographical resources.

Use the country and regional comparison
charts if the map remains unavailable.

### Issue 7 — Dashboard Loads Slowly

The first execution of an analytical query
may require additional processing time.

Subsequent requests with identical filters
can reuse cached analytical results.

Review the terminal for Neo4j query
execution timing information.

### Issue 8 — Report Generation Failure

Verify that Matplotlib and ReportLab
are installed.

```bash
python -m pip check
```

Ensure that the selected analytical
scope contains matching records.

---

### Issue 9 — MemoryError During Automated Testing

Close unnecessary applications and execute the cleansing and Neo4j
integration tests separately as described in Section 6. Do not interpret
a setup error as a failed data validation assertion.

## 13. Closing the Application

To stop the Streamlit dashboard, press:

```text
Ctrl + C
```

To deactivate the Python virtual environment:

```bash
deactivate
```

The Neo4j instance may be stopped through
Neo4j Desktop when it is no longer required.

Stopping the instance does not delete
the stored database.

---

## 14. Known Data and System Limitations

- The source dataset covers 1970–2017.
- Source records for 1993 are unavailable.
- Some records contain incomplete dates.
- Some geographical coordinates are missing.
- Some records lack named attribution.
- Reported casualty information is incomplete.
- Historical country names may differ from
  modern geographical boundaries.
- Data completeness does not establish
  factual accuracy.
- Historical information should not be
  interpreted as a prediction of current risk.
- The interactive world map may require
  internet access.
- Cached information may remain available
  until the cache expires.

---

## 15. Security and Data Management

Database credentials must be stored
in the local .env file.

Do not commit the following to GitHub:

- .env
- .venv/
- Raw dataset files
- Cleansed dataset files
- Kaggle authentication credentials
- Database passwords
- Local database backup files

The dashboard uses analytical read queries.

The default application startup command
binds the dashboard to the local computer.

---

## 16. Supporting Documentation

Additional technical information is available in:

- README.md
- docs/profiling_report.md
- docs/cleansing_report.md
- docs/database_design.md
- docs/dashboard_uat_report.md

The Global Terrorism Database is the
primary source of historical information
used by the application.

---

End of Document
