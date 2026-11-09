# Global Terrorism Analysis

Group project analyzing the Global Terrorism Database (1970–2017): data profiling, cleansing, a Neo4j graph database, and a BI dashboard.

## Project structure

```
data/raw/      Raw Kaggle CSV (not committed to Git)
data/clean/    Cleansed data (not committed to Git)
docs/          Business terms, profiling report, findings
notebooks/     Exploratory notebooks
scripts/       Profiling, cleansing, and Neo4j load scripts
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

Run all commands from the project root.

```bash
python scripts/profile_gtd.py
```

Output: `docs/profiling_report.md`

## Team workflow

- Create a branch for each task: `git checkout -b <task-name>`
- Open a Pull Request to merge into `main`
- Do not commit data files, `.venv/`, or `kaggle.json`
