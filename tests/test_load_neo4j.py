"""
Automated tests for the graph built by scripts/load_neo4j.py.

Connects to the Neo4j instance configured via .env / NEO4J_* environment
variables (see .env.example) and checks it against docs/database_design.md.
Skips the whole module if the database isn't reachable, so the rest of the
test suite still runs without a live Neo4j.
"""

import os

import pandas as pd
import pytest
from neo4j.exceptions import Neo4jError, ServiceUnavailable

from scripts import load_neo4j as neo

CONSTRAINT_NAMES = [
    "incident_id", "group_name", "city_key", "country_name",
    "region_name", "attack_name", "target_name", "weapon_name",
    "year_value", "date_value",
]


@pytest.fixture(scope="module")
def session():
    try:
        driver = neo.get_driver()
    except KeyError:
        pytest.skip("NEO4J_PASSWORD not set")
    database = os.environ.get("NEO4J_DATABASE", "neo4j")
    try:
        sess = driver.session(database=database)
        sess.run("RETURN 1").consume()
    except (ServiceUnavailable, Neo4jError, OSError) as exc:
        pytest.skip(f"Neo4j not reachable: {exc}")
    yield sess
    sess.close()
    driver.close()


@pytest.fixture(scope="module")
def clean_df():
    if not neo.CLEAN_FILE.exists():
        pytest.skip(f"clean data not found at {neo.CLEAN_FILE}; run scripts/clean_gtd.py first")
    return pd.read_csv(neo.CLEAN_FILE, low_memory=False)


def test_constraints_exist(session):
    names = {row["name"] for row in session.run("SHOW CONSTRAINTS YIELD name RETURN name")}
    for name in CONSTRAINT_NAMES:
        assert name in names


@pytest.mark.parametrize("label,expected", neo.EXPECTED_NODES.items())
def test_node_counts(session, label, expected):
    actual = session.run(f"MATCH (n:{label}) RETURN count(n) AS n").single()["n"]
    assert actual == expected


@pytest.mark.parametrize("rel,expected", neo.EXPECTED_RELS.items())
def test_relationship_counts(session, rel, expected):
    actual = session.run(f"MATCH ()-[r:{rel}]->() RETURN count(r) AS n").single()["n"]
    assert actual == expected


def test_city_count_at_least_design_minimum(session):
    actual = session.run("MATCH (c:City) RETURN count(c) AS n").single()["n"]
    assert actual >= 36_673


def test_group_count_matches_named_groups_in_clean_data(session, clean_df):
    expected = clean_df.loc[clean_df["gname"] != "Unknown", "gname"].nunique()
    actual = session.run("MATCH (g:Group) RETURN count(g) AS n").single()["n"]
    assert actual == expected


def test_no_unknown_group_node(session):
    actual = session.run("MATCH (g:Group {name: 'Unknown'}) RETURN count(g) AS n").single()["n"]
    assert actual == 0


def test_carried_out_count_matches_named_incidents(session, clean_df):
    expected = int((clean_df["gname"] != "Unknown").sum())
    actual = session.run("MATCH ()-[r:CARRIED_OUT]->() RETURN count(r) AS n").single()["n"]
    assert actual == expected


def test_attribution_rate_matches_clean_data(session, clean_df):
    expected = (clean_df["gname"] != "Unknown").mean()
    actual = session.run(
        "MATCH (i:Incident) "
        "RETURN avg(CASE WHEN EXISTS { (i)<-[:CARRIED_OUT]-() } THEN 1.0 ELSE 0.0 END) AS rate"
    ).single()["rate"]
    assert actual == pytest.approx(expected, abs=1e-6)


@pytest.mark.parametrize("rel", ["OCCURRED_IN", "USED_METHOD", "TARGETED", "USED_WEAPON", "OCCURRED_IN_YEAR"])
def test_every_incident_has_exactly_one(session, rel):
    bad = session.run(
        f"MATCH (i:Incident) OPTIONAL MATCH (i)-[r:{rel}]->() "
        "WITH i, count(r) AS c WHERE c <> 1 RETURN count(i) AS n"
    ).single()["n"]
    assert bad == 0


def test_every_date_has_exactly_one_year(session):
    bad = session.run(
        "MATCH (d:Date) OPTIONAL MATCH (d)-[r:IN_YEAR]->() "
        "WITH d, count(r) AS c WHERE c <> 1 RETURN count(d) AS n"
    ).single()["n"]
    assert bad == 0


def test_year_count_matches_distinct_years(session, clean_df):
    expected = int(clean_df["iyear"].nunique())
    actual = session.run("MATCH (y:Year) RETURN count(y) AS n").single()["n"]
    assert actual == expected


def test_occurred_on_count_matches_known_dates(session, clean_df):
    has_date = clean_df["imonth"].notna() & clean_df["iday"].notna()
    expected = int(has_date.sum())
    actual = session.run("MATCH ()-[r:OCCURRED_ON]->() RETURN count(r) AS n").single()["n"]
    assert actual == expected


def test_active_in_count_matches_named_group_country_pairs(session, clean_df):
    pairs = clean_df.loc[clean_df["gname"] != "Unknown", ["gname", "country_txt"]].drop_duplicates()
    expected = len(pairs)
    actual = session.run("MATCH ()-[r:ACTIVE_IN]->() RETURN count(r) AS n").single()["n"]
    assert actual == expected


def test_location_set_only_when_coordinates_known(session, clean_df):
    expected = int(clean_df["latitude"].notna().sum())
    actual = session.run("MATCH (i:Incident) WHERE i.location IS NOT NULL RETURN count(i) AS n").single()["n"]
    assert actual == expected


def test_top_group_matches_profiling_report(session):
    """Regression check against docs/profiling_report.md section 7."""
    row = session.run(
        "MATCH (g:Group)-[:CARRIED_OUT]->(i:Incident) "
        "RETURN g.name AS name, count(i) AS incidents "
        "ORDER BY incidents DESC LIMIT 1"
    ).single()
    assert row["name"] == "Taliban"
    assert row["incidents"] == 7478


def test_year_2014_matches_profiling_report(session):
    """Regression check against docs/profiling_report.md section 8."""
    row = session.run(
        "MATCH (y:Year {value: 2014})<-[:OCCURRED_IN_YEAR]-(i:Incident) "
        "RETURN count(i) AS incidents, sum(i.nkill) AS fatalities"
    ).single()
    assert row["incidents"] == 16_903
    assert row["fatalities"] == 44_490


def test_vehicle_weapon_relabel(session):
    row = session.run("MATCH (w:WeaponType {name: 'Vehicle'}) RETURN w.label AS label").single()
    assert row is not None
    assert row["label"].startswith("Vehicle (not to include")
