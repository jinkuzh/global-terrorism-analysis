"""
Tests for scripts/clean_gtd.py.

Runs the cleansing pipeline against the raw Kaggle CSV into a scratch
output/report pair (so it never clobbers the committed data/clean or docs
files) and checks the result against every rule in
docs/database_design.md's "Design decisions from profiling" table. Needs
the raw CSV at data/raw/globalterrorismdb_0718dist.csv; skips if missing.
"""

from pathlib import Path

import pandas as pd
import pytest

from scripts import clean_gtd

RAW_FILE = Path("data/raw/globalterrorismdb_0718dist.csv")

pytestmark = pytest.mark.skipif(not RAW_FILE.exists(), reason=f"raw dataset not found at {RAW_FILE}")


@pytest.fixture(scope="module")
def raw_df():
    return pd.read_csv(RAW_FILE, encoding="ISO-8859-1", low_memory=False)


@pytest.fixture(scope="module")
def clean_outputs(tmp_path_factory):
    out_dir = tmp_path_factory.mktemp("clean_gtd")
    output_file = out_dir / "gtd_cleaned.csv"
    report_file = out_dir / "cleansing_report.md"
    clean_gtd.clean_gtd(RAW_FILE, output_file, report_file)
    return output_file, report_file


@pytest.fixture(scope="module")
def clean_df(clean_outputs):
    output_file, _ = clean_outputs
    return pd.read_csv(output_file, low_memory=False)


@pytest.fixture(scope="module")
def report_text(clean_outputs):
    _, report_file = clean_outputs
    return report_file.read_text(encoding="utf-8")


def test_no_rows_dropped_or_added(raw_df, clean_df):
    assert len(clean_df) == len(raw_df)
    assert set(clean_df["eventid"]) == set(raw_df["eventid"])


def test_eventid_unique(clean_df):
    assert clean_df["eventid"].duplicated().sum() == 0


def test_expected_columns_present(clean_df):
    expected = set(clean_gtd.COLUMNS) | {"event_date", "city_provstate", "city_key", "weapon_name"}
    assert expected.issubset(set(clean_df.columns))
    assert clean_df.shape[1] == 32


@pytest.mark.parametrize("col", ["property", "claimed", "doubtterr"])
def test_unknown_codes_nulled(clean_df, col):
    assert not (clean_df[col] == -9).any()
    values = set(clean_df[col].dropna().unique())
    assert values <= {0, 1}


def test_month_day_zero_nulled(clean_df):
    assert (clean_df["imonth"] == 0).sum() == 0
    assert (clean_df["iday"] == 0).sum() == 0
    assert clean_df["imonth"].isna().any()
    assert clean_df["iday"].isna().any()


def test_event_date_set_only_when_month_and_day_known(clean_df):
    has_date = clean_df["event_date"].notna()
    both_known = clean_df["imonth"].notna() & clean_df["iday"].notna()
    assert (has_date == both_known).all()

    sample = clean_df[has_date].sample(min(1000, has_date.sum()), random_state=0)
    dates = pd.to_datetime(sample["event_date"])
    assert (dates.dt.year == sample["iyear"]).all()
    assert (dates.dt.month == sample["imonth"]).all()
    assert (dates.dt.day == sample["iday"]).all()


def test_coordinates_in_range(clean_df):
    lat, lon = clean_df["latitude"], clean_df["longitude"]
    assert lat.dropna().between(-90, 90).all()
    assert lon.dropna().between(-180, 180).all()


def test_city_fields_never_null(clean_df):
    assert clean_df["city"].isna().sum() == 0
    assert clean_df["city_provstate"].isna().sum() == 0
    assert clean_df["city_key"].isna().sum() == 0


def test_city_key_format(clean_df):
    sample = clean_df.sample(min(1000, len(clean_df)), random_state=0)
    expected = sample["country_txt"] + "|" + sample["city_provstate"] + "|" + sample["city"]
    assert (sample["city_key"] == expected).all()


def test_unknown_city_collapses_to_one_node_per_country(clean_df):
    unknown_city = clean_df["city"].eq("Unknown")
    assert (clean_df.loc[unknown_city, "city_provstate"] == "Unknown").all()


def test_weapon_name_relabel(clean_df, raw_df):
    assert not clean_df["weapon_name"].str.startswith("Vehicle (").any()
    assert (clean_df["weaptype1_txt"] == raw_df["weaptype1_txt"]).all()
    is_vehicle = raw_df["weaptype1_txt"].str.startswith("Vehicle (")
    assert (clean_df.loc[is_vehicle, "weapon_name"] == "Vehicle").all()


def test_group_name_never_null(clean_df):
    assert clean_df["gname"].isna().sum() == 0


@pytest.mark.parametrize("col", ["nkill", "nwound", "nkillter"])
def test_casualty_fields_preserved_exactly(raw_df, clean_df, col):
    assert clean_df[col].equals(raw_df[col])


def test_country_and_region_codes_unchanged(raw_df, clean_df):
    assert clean_df["country"].equals(raw_df["country"])
    assert clean_df["region"].equals(raw_df["region"])


def test_known_cleansing_report_counts(raw_df, clean_df):
    """Pins the cleansing counts to the numbers in docs/cleansing_report.md."""
    assert int((raw_df["property"] == -9).sum()) == 21_386
    assert int((raw_df["claimed"] == -9).sum()) == 1_474
    assert int((raw_df["doubtterr"] == -9).sum()) == 13_784
    assert int((raw_df["imonth"] == 0).sum()) == 20
    assert int((raw_df["iday"] == 0).sum()) == 891
    missing_coords = raw_df[["latitude", "longitude"]].isna().any(axis=1)
    assert int(missing_coords.sum()) == 4_557
    assert int((clean_df["gname"] != "Unknown").sum()) == 98_909
    assert int((clean_df["gname"] == "Unknown").sum()) == 82_782
    assert clean_df.loc[clean_df["gname"] != "Unknown", "gname"].nunique() == 3_536
    assert clean_df["city_key"].nunique() == 40_669
    assert len(clean_df) == 181_691
    assert clean_df.shape[1] == 32


def test_report_shows_all_checks_passed(report_text):
    assert "Automated cleansing checks: PASS" in report_text
    assert "of" in report_text and "checks passed" in report_text
    assert "FAIL" not in report_text
