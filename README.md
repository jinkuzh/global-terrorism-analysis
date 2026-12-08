# Global Terrorism Analysis

Group project analyzing the Global Terrorism Database (1970–2017): data profiling, cleansing, a Neo4j graph database, and a BI dashboard.

## Project structure

```
data/raw/      Raw Kaggle CSV (not committed to Git)
data/clean/    Cleansed data (not committed to Git)
docs/          Business terms, profiling/cleansing reports, database design, dashboard user guide, UAT report
notebooks/     Exploratory notebooks
scripts/       Profiling, cleansing, and Neo4j load scripts
dashboard/     Streamlit BI dashboard (connects to Neo4j)
tests/         Automated tests for the cleansing pipeline and the live graph
```

## Setup

Requires Python 3.10 or later.

**1. Clone the repository**

```bash
git clone https://github.com/<owner>/global-terrorism-analysis.git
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
.venv\Scripts\Activate.ps1
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Download the dataset**

Option A: download from https://www.kaggle.com/datasets/START-UMD/gtd, unzip, and put `globalterrorismdb_0718dist.csv` in `data/raw/`.

Option B: with a Kaggle API token in `~/.kaggle/kaggle.json` (never commit this file):

```bash
kaggle datasets download -d START-UMD/gtd -p data/raw --unzip
```

## Run

Run all commands from the project root, in order.

**1. Profile the raw data (optional)**

```bash
python scripts/profile_gtd.py
```

Output: `docs/profiling_report.md`

**2. Clean and validate**

```bash
python scripts/clean_gtd.py
```

Writes `data/clean/gtd_cleaned.csv` and `docs/cleansing_report.md`. Stops with an error instead of writing output if any validation check fails.

**3. Configure the database**

```bash
cp .env.example .env
```

Set `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD` / `NEO4J_DATABASE` for your running Neo4j instance (Desktop or server). Never commit `.env`.

**4. Load the graph**

```bash
python scripts/load_neo4j.py --verify
```

Creates constraints/indexes (including the Year/Date dimensions and the Group→Country `ACTIVE_IN` aggregate), loads all nodes and relationships, and prints a count check against the documented design (`docs/database_design.md`).

**5. Verify**

```bash
pytest tests/ -v
```

Runs all 56 automated tests (20 cleansing + 36 Neo4j integration) covering both the cleansed data and the live graph.

**6. Launch the dashboard**

```bash
python -m streamlit run dashboard/app.py --server.address 127.0.0.1
```

Open `http://127.0.0.1:8501`. The Executive Overview page loads by default; use the sidebar to move between the six analytical sections (Executive Overview, Temporal Trends, Geographic Analysis, Group Attribution, Casualty Analysis, Data Governance) and the global Year / Region / Country filters. Download aggregated tables as CSV from any page, or use "Generate PDF Report & Chart" for a PDF summary and high-resolution chart image. See `docs/dashboard_user_guide.md` for full usage details and `docs/dashboard_uat_report.md` for the dashboard integration / UAT results.

**Known limitations:** 1993 has no source records (shown as a gap, not zero); the interactive world map needs internet access, with country/regional charts as a fallback; historical country and region names may not match modern geographical boundaries.

## Team workflow

- Create a branch for each task: `git checkout -b <task-name>`
- Open a Pull Request to merge into `main`
- Do not commit data files, `.venv/`, or `kaggle.json`
