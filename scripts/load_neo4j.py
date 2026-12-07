"""
DB Creation Script - Load the cleansed GTD data into Neo4j

Builds the graph described in docs/database_design.md (constraints,
indexes, lookup nodes, Incident nodes, relationships) from
data/clean/gtd_cleaned.csv, produced by scripts/clean_gtd.py.

Usage (from the project root):
    python scripts/load_neo4j.py            # create constraints + load data
    python scripts/load_neo4j.py --verify    # load, then print count checks
    python scripts/load_neo4j.py --verify-only   # skip loading, only verify

Connection (environment variables, read from .env if present):
    NEO4J_URI       bolt://localhost:7687 (default)
    NEO4J_USER      neo4j (default)
    NEO4J_PASSWORD  required
    NEO4J_DATABASE  neo4j (default)
"""

import argparse
import os
from pathlib import Path

import pandas as pd
from neo4j import GraphDatabase
from neo4j.spatial import WGS84Point

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

CLEAN_FILE = Path("data/clean/gtd_cleaned.csv")
BATCH_SIZE = 2000

CONSTRAINTS = [
    "CREATE CONSTRAINT incident_id IF NOT EXISTS FOR (i:Incident) REQUIRE i.eventid IS UNIQUE",
    "CREATE CONSTRAINT group_name IF NOT EXISTS FOR (g:Group) REQUIRE g.name IS UNIQUE",
    "CREATE CONSTRAINT city_key IF NOT EXISTS FOR (c:City) REQUIRE c.key IS UNIQUE",
    "CREATE CONSTRAINT country_name IF NOT EXISTS FOR (c:Country) REQUIRE c.name IS UNIQUE",
    "CREATE CONSTRAINT region_name IF NOT EXISTS FOR (r:Region) REQUIRE r.name IS UNIQUE",
    "CREATE CONSTRAINT attack_name IF NOT EXISTS FOR (a:AttackType) REQUIRE a.name IS UNIQUE",
    "CREATE CONSTRAINT target_name IF NOT EXISTS FOR (t:TargetType) REQUIRE t.name IS UNIQUE",
    "CREATE CONSTRAINT weapon_name IF NOT EXISTS FOR (w:WeaponType) REQUIRE w.name IS UNIQUE",
    "CREATE CONSTRAINT year_value IF NOT EXISTS FOR (y:Year) REQUIRE y.value IS UNIQUE",
    "CREATE CONSTRAINT date_value IF NOT EXISTS FOR (d:Date) REQUIRE d.value IS UNIQUE",
]
INDEXES = [
    "CREATE INDEX incident_success IF NOT EXISTS FOR (i:Incident) ON (i.success)",
    "CREATE POINT INDEX incident_location IF NOT EXISTS FOR (i:Incident) ON (i.location)",
]

# Expected counts from the "Expected size" table in docs/database_design.md
EXPECTED_NODES = {
    "Incident": 181_691,
    "Country": 205,
    "Region": 12,
    "AttackType": 9,
    "TargetType": 22,
    "WeaponType": 12,
    "Year": 47,
    "Date": 16_070,
}
EXPECTED_RELS = {
    "OCCURRED_IN": 181_691,
    "USED_METHOD": 181_691,
    "TARGETED": 181_691,
    "USED_WEAPON": 181_691,
    "IN_REGION": 205,
    "OCCURRED_IN_YEAR": 181_691,
    "OCCURRED_ON": 180_800,
    "IN_YEAR": 16_070,
    "ACTIVE_IN": 5_171,
}


def get_driver():
    uri = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    user = os.environ.get("NEO4J_USER", "neo4j")
    password = os.environ["NEO4J_PASSWORD"]
    return GraphDatabase.driver(uri, auth=(user, password))


def load_clean_data() -> pd.DataFrame:
    df = pd.read_csv(CLEAN_FILE, low_memory=False)
    df["event_date"] = pd.to_datetime(df["event_date"], errors="coerce").dt.date
    return df


def chunks(df: pd.DataFrame, size: int):
    for start in range(0, len(df), size):
        yield df.iloc[start:start + size]


def run_batches(session, query: str, df: pd.DataFrame, to_rows):
    for batch in chunks(df, BATCH_SIZE):
        rows = [to_rows(row) for row in batch.itertuples(index=False)]
        session.run(query, rows=rows)


def create_constraints_and_indexes(session):
    for stmt in CONSTRAINTS + INDEXES:
        session.run(stmt)


def load_lookups(session, df: pd.DataFrame):
    regions = df[["region_txt", "region"]].drop_duplicates()
    session.run(
        "UNWIND $rows AS row MERGE (r:Region {name: row.name}) SET r.code = row.code",
        rows=[{"name": r.region_txt, "code": int(r.region)} for r in regions.itertuples(index=False)],
    )

    countries = df[["country_txt", "country", "region_txt"]].drop_duplicates()
    session.run(
        """
        UNWIND $rows AS row
        MERGE (c:Country {name: row.name})
        SET c.code = row.code
        WITH c, row
        MATCH (r:Region {name: row.region_name})
        MERGE (c)-[:IN_REGION]->(r)
        """,
        rows=[{"name": r.country_txt, "code": int(r.country), "region_name": r.region_txt}
              for r in countries.itertuples(index=False)],
    )

    cities = df[["city_key", "city", "city_provstate", "country_txt"]].drop_duplicates(subset=["city_key"])
    session.run(
        """
        UNWIND $rows AS row
        MERGE (c:City {key: row.key})
        SET c.name = row.name, c.provstate = row.provstate
        WITH c, row
        MATCH (co:Country {name: row.country_name})
        MERGE (c)-[:IN_COUNTRY]->(co)
        """,
        rows=[{"key": r.city_key, "name": r.city, "provstate": r.city_provstate, "country_name": r.country_txt}
              for r in cities.itertuples(index=False)],
    )

    attacks = df[["attacktype1_txt", "attacktype1"]].drop_duplicates()
    session.run(
        "UNWIND $rows AS row MERGE (a:AttackType {name: row.name}) SET a.code = row.code",
        rows=[{"name": r.attacktype1_txt, "code": int(r.attacktype1)} for r in attacks.itertuples(index=False)],
    )

    targets = df[["targtype1_txt", "targtype1"]].drop_duplicates()
    session.run(
        "UNWIND $rows AS row MERGE (t:TargetType {name: row.name}) SET t.code = row.code",
        rows=[{"name": r.targtype1_txt, "code": int(r.targtype1)} for r in targets.itertuples(index=False)],
    )

    weapons = df[["weapon_name", "weaptype1", "weaptype1_txt"]].drop_duplicates(subset=["weapon_name"])
    session.run(
        "UNWIND $rows AS row MERGE (w:WeaponType {name: row.name}) SET w.code = row.code, w.label = row.label",
        rows=[{"name": r.weapon_name, "code": int(r.weaptype1), "label": r.weaptype1_txt}
              for r in weapons.itertuples(index=False)],
    )

    groups = df.loc[df["gname"] != "Unknown", "gname"].drop_duplicates()
    session.run(
        "UNWIND $rows AS row MERGE (g:Group {name: row})",
        rows=list(groups),
    )

    years = df["iyear"].dropna().unique()
    session.run(
        "UNWIND $rows AS row MERGE (y:Year {value: row})",
        rows=[int(y) for y in years],
    )

    dated = df.loc[df["event_date"].notna(), ["event_date", "iyear"]].drop_duplicates(subset=["event_date"])
    session.run(
        """
        UNWIND $rows AS row
        MERGE (d:Date {value: row.date})
        WITH d, row
        MATCH (y:Year {value: row.year})
        MERGE (d)-[:IN_YEAR]->(y)
        """,
        rows=[{"date": r.event_date, "year": int(r.iyear)} for r in dated.itertuples(index=False)],
    )


def load_group_countries(session, df: pd.DataFrame):
    pairs = df.loc[df["gname"] != "Unknown", ["gname", "country_txt"]].drop_duplicates()
    session.run(
        """
        UNWIND $rows AS row
        MATCH (g:Group {name: row.gname})
        MATCH (c:Country {name: row.country})
        MERGE (g)-[:ACTIVE_IN]->(c)
        """,
        rows=[{"gname": r.gname, "country": r.country_txt} for r in pairs.itertuples(index=False)],
    )


def incident_row(r) -> dict:
    location = None
    if pd.notna(r.latitude) and pd.notna(r.longitude):
        location = WGS84Point((r.longitude, r.latitude))
    return {
        "eventid": int(r.eventid),
        "year": int(r.iyear),
        "date": r.event_date if pd.notna(r.event_date) else None,
        "extended": bool(r.extended),
        "success": bool(r.success),
        "suicide": bool(r.suicide),
        "nkill": None if pd.isna(r.nkill) else float(r.nkill),
        "nwound": None if pd.isna(r.nwound) else float(r.nwound),
        "nkillter": None if pd.isna(r.nkillter) else float(r.nkillter),
        "property": None if pd.isna(r.property) else bool(r.property),
        "claimed": None if pd.isna(r.claimed) else bool(r.claimed),
        "doubtterr": None if pd.isna(r.doubtterr) else bool(r.doubtterr),
        "location": location,
        "city_key": r.city_key,
        "attacktype": r.attacktype1_txt,
        "targtype": r.targtype1_txt,
        "weaptype": r.weapon_name,
        "gname": r.gname,
    }


def load_incidents(session, df: pd.DataFrame):
    query = """
    UNWIND $rows AS row
    MERGE (i:Incident {eventid: row.eventid})
    SET i.extended = row.extended, i.success = row.success, i.suicide = row.suicide,
        i.nkill = row.nkill, i.nwound = row.nwound, i.nkillter = row.nkillter,
        i.property = row.property, i.claimed = row.claimed, i.doubtterr = row.doubtterr,
        i.location = row.location
    WITH i, row
    MATCH (y:Year {value: row.year})
    MERGE (i)-[:OCCURRED_IN_YEAR]->(y)
    WITH i, row
    FOREACH (_ IN CASE WHEN row.date IS NOT NULL THEN [1] ELSE [] END |
        MERGE (d:Date {value: row.date})
        MERGE (i)-[:OCCURRED_ON]->(d)
    )
    WITH i, row
    MATCH (c:City {key: row.city_key})
    MERGE (i)-[:OCCURRED_IN]->(c)
    WITH i, row
    MATCH (a:AttackType {name: row.attacktype})
    MERGE (i)-[:USED_METHOD]->(a)
    WITH i, row
    MATCH (t:TargetType {name: row.targtype})
    MERGE (i)-[:TARGETED]->(t)
    WITH i, row
    MATCH (w:WeaponType {name: row.weaptype})
    MERGE (i)-[:USED_WEAPON]->(w)
    """
    run_batches(session, query, df, incident_row)


def load_carried_out(session, df: pd.DataFrame):
    named = df.loc[df["gname"] != "Unknown", ["gname", "eventid"]]
    query = """
    UNWIND $rows AS row
    MATCH (g:Group {name: row.gname})
    MATCH (i:Incident {eventid: row.eventid})
    MERGE (g)-[:CARRIED_OUT]->(i)
    """
    run_batches(session, query, named, lambda r: {"gname": r.gname, "eventid": int(r.eventid)})


def verify(session) -> bool:
    ok = True
    print("\n--- Node counts ---")
    for label, expected in EXPECTED_NODES.items():
        actual = session.run(f"MATCH (n:{label}) RETURN count(n) AS n").single()["n"]
        status = "OK" if actual == expected else "MISMATCH"
        ok &= actual == expected
        print(f"{label:12s} expected {expected:>8,}  actual {actual:>8,}  [{status}]")

    print("\n--- Relationship counts ---")
    for rel, expected in EXPECTED_RELS.items():
        actual = session.run(f"MATCH ()-[r:{rel}]->() RETURN count(r) AS n").single()["n"]
        status = "OK" if actual == expected else "MISMATCH"
        ok &= actual == expected
        print(f"{rel:14s} expected {expected:>8,}  actual {actual:>8,}  [{status}]")

    attribution = session.run(
        "MATCH (i:Incident) RETURN avg(CASE WHEN EXISTS { (i)<-[:CARRIED_OUT]-() } THEN 1.0 ELSE 0.0 END) AS rate"
    ).single()["rate"]
    print(f"\nAttribution rate: {attribution * 100:.1f}% (design doc: 54.4%)")
    return ok


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true", help="run count verification after loading")
    parser.add_argument("--verify-only", action="store_true", help="skip loading, only run verification")
    args = parser.parse_args()

    driver = get_driver()
    database = os.environ.get("NEO4J_DATABASE", "neo4j")
    try:
        with driver.session(database=database) as session:
            if not args.verify_only:
                df = load_clean_data()
                create_constraints_and_indexes(session)
                load_lookups(session, df)
                load_incidents(session, df)
                load_carried_out(session, df)
                load_group_countries(session, df)
                print(f"Loaded {len(df):,} incidents into Neo4j.")
            if args.verify or args.verify_only:
                ok = verify(session)
                if not ok:
                    raise SystemExit(1)
    finally:
        driver.close()


if __name__ == "__main__":
    main()
