"""
Run Python Profiling - Global Terrorism Database (GTD)

Usage (from the project root):
    python scripts/profile_gtd.py

Reads  data/raw/globalterrorismdb_0718dist.csv
Writes docs/profiling_report.md  (numbers for the "Document findings" task)
"""

from pathlib import Path
import pandas as pd

RAW_FILE = Path("data/raw/globalterrorismdb_0718dist.csv")
REPORT = Path("docs/profiling_report.md")

# Fields defined in the Business Terms Glossary
KEY_FIELDS = [
    "eventid", "iyear", "imonth", "iday", "extended",
    "country_txt", "region_txt", "provstate", "city", "latitude", "longitude",
    "attacktype1_txt", "targtype1_txt", "weaptype1_txt", "gname",
    "success", "suicide", "nkill", "nkillter", "nwound",
    "property", "claimed", "doubtterr",
]
CATEGORICAL = ["region_txt", "attacktype1_txt", "targtype1_txt", "weaptype1_txt"]
NUMERIC = ["nkill", "nwound", "nkillter"]
UNKNOWN_CODES = [-9, -99]


def md_table(df: pd.DataFrame) -> str:
    """Render a DataFrame as a markdown table without extra dependencies."""
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(str(v) for v in row) + " |")
    return "\n".join(lines)


def main() -> None:
    df = pd.read_csv(RAW_FILE, encoding="ISO-8859-1", low_memory=False)
    out = ["# GTD Profiling Report", ""]

    # 1. Overview
    out += ["## 1. Overview", "",
            f"- Rows: {len(df):,}",
            f"- Columns: {df.shape[1]}",
            f"- Years: {df['iyear'].min()} to {df['iyear'].max()}",
            f"- Duplicate eventid: {df['eventid'].duplicated().sum():,}",
            f"- Fully duplicated rows: {df.duplicated().sum():,}", ""]

    # 2. Missing values across all columns
    missing = (df.isna().mean() * 100).round(1)
    out += ["## 2. Missing values", "",
            f"- Columns more than 90% empty: {(missing > 90).sum()}",
            f"- Columns more than 50% empty: {(missing > 50).sum()}",
            f"- Columns with no missing values: {(missing == 0).sum()}", ""]

    # 3. Key fields profile
    rows = []
    for col in KEY_FIELDS:
        if col not in df.columns:
            rows.append([col, "NOT FOUND", "", "", ""])
            continue
        s = df[col]
        unknown = s.isin(UNKNOWN_CODES).sum() if pd.api.types.is_numeric_dtype(s) else 0
        rows.append([col, str(s.dtype), f"{s.isna().mean() * 100:.1f}%",
                     f"{unknown:,}", f"{s.nunique():,}"])
    out += ["## 3. Key fields", "",
            md_table(pd.DataFrame(rows, columns=["Field", "Type", "Missing", "-9/-99 codes", "Distinct"])), ""]

    # 4. Date quality
    years = set(df["iyear"].unique())
    missing_years = [y for y in range(df["iyear"].min(), df["iyear"].max() + 1) if y not in years]
    out += ["## 4. Date quality", "",
            f"- imonth = 0 (unknown month): {(df['imonth'] == 0).sum():,}",
            f"- iday = 0 (unknown day): {(df['iday'] == 0).sum():,}",
            f"- Years with no records: {missing_years or 'none'}", ""]

    # 5. Numeric fields
    desc = df[NUMERIC].describe().T.round(2).reset_index().rename(columns={"index": "Field"})
    out += ["## 5. Casualty fields", "", md_table(desc), ""]

    # 6. Category distributions
# 6. Category distributions
    out += ["## 6. Category distributions", ""]
    for col in CATEGORICAL:
        top = df[col].value_counts().rename("Incidents").reset_index()
        top["Share"] = (top["Incidents"] / len(df) * 100).round(1)
        out += [f"### {col}", "", md_table(top.head(12)), ""]

    # 7. Perpetrator groups
    unknown_share = (df["gname"] == "Unknown").mean() * 100
    top_groups = df.loc[df["gname"] != "Unknown", "gname"].value_counts().head(10)
    out += ["## 7. Perpetrator groups", "",
            f"- Incidents with gname = 'Unknown': {unknown_share:.1f}%",
            f"- Distinct named groups: {df['gname'].nunique() - 1:,}", "",
            md_table(pd.DataFrame({"Group": top_groups.index, "Incidents": top_groups.values})), ""]

    # 8. Trend by year
    by_year = df.groupby("iyear").agg(Incidents=("eventid", "count"), Fatalities=("nkill", "sum")).reset_index()
    by_year["Fatalities"] = by_year["Fatalities"].astype(int)
    out += ["## 8. Incidents by year", "", md_table(by_year), ""]

    # 9. Coordinates
    bad_coords = (~df["latitude"].between(-90, 90) | ~df["longitude"].between(-180, 180)) & df["latitude"].notna()
    out += ["## 9. Coordinates", "",
            f"- Missing latitude/longitude: {df['latitude'].isna().sum():,}",
            f"- Out-of-range coordinates: {bad_coords.sum():,}", ""]

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(out), encoding="utf-8")
    print(f"Report written to {REPORT}")


if __name__ == "__main__":
    main()
