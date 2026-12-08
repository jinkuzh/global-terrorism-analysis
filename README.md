# Global Terrorism Analysis

Group project analyzing the Global Terrorism Database (1970–2017): data profiling, cleansing, a Neo4j graph database, and a BI dashboard.

## Dashboard overview

GTD Analytics is a Streamlit and Plotly dashboard backed by Neo4j. The project retains 181,691 historical records and prepares 32 cleansed columns (28 selected source fields and four derived fields).

| Page | Functionality |
|---|---|
| Executive Overview | Dataset metrics, historical trends, regional distribution, primary-category aggregates, data coverage and key findings |
| Temporal Trends | Annual and monthly comparisons, year-over-year changes and country-level contributions |
| Geographic Analysis | World map, country and regional comparisons |
| Group Attribution | Attribution coverage, historical trends and alphabetical group reference with recorded counts and shares |
| Casualty Analysis | Aggregate reported human impact and reporting coverage |
| Data Governance | Completeness, graph inventory, lineage and validation information |
| Incident Search | Historical reference search, optional filters, broad classification summaries, paginated results and current-page CSV export |

The six analytical pages use the global year, region and country filters (except the live graph inventory). Incident Search has independent filters. The original analytical pages support PDF summaries and PNG chart exports; CSV options vary by page. The original PDF reports do not include every newly added section.

## Project structure

```
data/raw/      Raw Kaggle CSV (not committed to Git)
data/clean/    Cleansed data (not committed to Git)
docs/          Business terms, profiling/cleansing reports, database design, dashboard user guide, UAT report
notebooks/     Exploratory notebooks
scripts/       Profiling, cleansing, and Neo4j load scripts
dashboard/     Streamlit application and analytical modules
tests/         Automated cleansing and Neo4j integration tests
```

## Setup

Requires Python 3.10 or later (subject to dependency compatibility), Git, and a running Neo4j instance. The dashboard was developed using Python 3.14.10 and Neo4j Desktop. Use a Python version supported by all dependencies.

**1. Clone the repository**

```bash
git clone https://github.com/jinkuzh/global-terrorism-analysis.git
cd global-terrorism-analysis
```

**2. Create and activate a virtual environment**

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**3. Install dependencies**

```bash
python -m pip install -r requirements.txt
```

**4. Download the dataset**

Option A: download from https://www.kaggle.com/datasets/START-UMD/gtd, unzip, and put `globalterrorismdb_0718dist.csv` in `data/raw/`.

Option B: with a Kaggle API token in `~/.kaggle/kaggle.json` (never commit this file):

```bash
kaggle datasets download -d START-UMD/gtd -p data/raw --unzip
```

**5. Install and configure Neo4j**

Install Neo4j Desktop (or use an existing compatible Neo4j instance), create and start a local database, and set its password. Copy `.env.example` to `.env` in the project root.

Windows (PowerShell):

```powershell
Copy-Item .env.example .env
```

macOS / Linux:

```bash
cp .env.example .env
```

Edit `.env` with your own connection details:

```dotenv
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=YOUR_LOCAL_PASSWORD
NEO4J_DATABASE=neo4j
```

Use the actual name of your database (for example, `gtd` or `neo4j`). Keep `.env` private and never commit credentials.

## Run

Run all commands from the project root.

```bash
python scripts/profile_gtd.py
```

Output: `docs/profiling_report.md`. Profiling is optional when reproducing the dashboard from the source dataset.

**Clean and validate the dataset**

```bash
python scripts/clean_gtd.py
```

Outputs: `data/clean/gtd_cleaned.csv` and `docs/cleansing_report.md`. The script stops with an error instead of writing output if a validation check fails.

**Load the graph and verify counts**

Use a fresh project database for the initial load. If an existing database already contains the current GTD graph, skip loading and use verification only.

```bash
python scripts/load_neo4j.py --verify
```

The loader creates the constraints and indexes described in the database design, including the Year and Date dimensions and the `ACTIVE_IN` aggregate relationship.

Verification without loading:

```bash
python scripts/load_neo4j.py --verify-only
```

**Run the automated tests**

```bash
python -m pytest tests/ -v -rs
```

The documented automated suite contains 56 tests (20 cleansing and 36 Neo4j integration). The integration tests require the configured Neo4j database to be running and loaded with the matching cleansed dataset. Review the actual results; these tests do not replace dashboard user acceptance testing.

**Launch the dashboard**

```bash
python -m streamlit run dashboard/app.py --server.address 127.0.0.1
```

Open the local URL displayed by Streamlit (normally http://127.0.0.1:8501). Executive Overview opens by default. Keep Neo4j running while using the dashboard.

Use the sidebar to navigate between the seven pages. The six analytical pages use global filters; Incident Search uses independent optional filters and paginated results. The original analytical pages provide PDF summaries and PNG charts; Incident Search provides a current-page CSV export.

## Documentation

- [Dashboard installation and user guide](docs/dashboard_user_guide.md)
- [Graph database design](docs/database_design.md)
- [Dashboard integration and UAT report](docs/dashboard_uat_report.md) — records testing of the earlier six-page dashboard. The integrated seven-page version requires final regression testing.
- [Data profiling report](docs/profiling_report.md)
- [Cleansing and validation report](docs/cleansing_report.md)

The existing UAT report is retained as historical evidence; it does not certify the newly integrated features.

## Known limitations

- The dataset covers 1970–2017, with no source coverage in 1993. Missing coverage is not treated as zero incidents.
- Recorded attribution and primary classifications are source data, not independently confirmed responsibility or complete descriptions.
- Missing casualty information is not treated as zero. Known-value averages use available measurements.
- Original incident narratives are not included in the loaded graph.
- Historical geographical labels may differ from modern boundaries. The world map may require internet access; tabular and chart alternatives remain available.
- Incident Search returns 25 records per page. The existing analytical PDF reports are summaries rather than full dashboard reproductions.

## Team workflow

- Create a branch for each task: `git checkout -b <task-name>`
- Open a Pull Request to merge into `main`
- Do not commit data files, `.venv/`, `.env`, or `kaggle.json`
