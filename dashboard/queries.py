"""
GTD Analytics - Analytical Query Module

Provides read-only, parameterized Cypher queries for the
Streamlit dashboard using Jinkun Zhao's revised Neo4j graph schema (December 6, 2026).
Reference: docs/database_design.md.

All schema-dependent analytical queries are maintained here.
"""

from .connection import run_query


# Shared graph traversal and global filtering conditions.
FILTERED_INCIDENTS = """
MATCH (y:Year)<-[:OCCURRED_IN_YEAR]-(i:Incident)
MATCH (i)-[:OCCURRED_IN]->(city:City)
      -[:IN_COUNTRY]->(c:Country)-[:IN_REGION]->(r:Region)
WHERE y.value >= $start_year
  AND y.value <= $end_year
  AND ($region IS NULL OR r.name = $region)
  AND ($country IS NULL OR c.name = $country)
"""


def filtered_query(statement, start_year=1970, end_year=2017,
                   region=None, country=None):
    """Execute a query using common analytical filters."""

    parameters = {
        "start_year": start_year,
        "end_year": end_year,
        "region": region,
        "country": country,
    }

    return run_query(
        FILTERED_INCIDENTS + statement,
        parameters
    )


# ==========================================
# 1. GLOBAL FILTER OPTIONS
# ==========================================

def get_filter_options():
    """Retrieve available years and geographical dimensions."""

    years = run_query("""
        MATCH (y:Year)
        RETURN y.value AS year
        ORDER BY year
    """)

    locations = run_query("""
        MATCH (c:Country)-[:IN_REGION]->(r:Region)
        RETURN r.name AS region, c.name AS country
        ORDER BY region, country
    """)

    return {
        "years": years["year"].tolist(),
        "regions": sorted(locations["region"].unique().tolist()),
        "locations": locations,
    }


# ==========================================
# 2. EXECUTIVE OVERVIEW
# ==========================================

def get_overview(**filters):
    """Retrieve executive-level summary statistics."""

    return filtered_query("""
        RETURN count(DISTINCT i) AS total_incidents,
               count(DISTINCT c) AS total_countries,
               count(DISTINCT r) AS total_regions,
               count(DISTINCT y.value) AS years_represented
    """, **filters)


# ==========================================
# 3. TEMPORAL TRENDS
# ==========================================

def get_yearly_trends(**filters):
    """Retrieve aggregated annual incident counts."""

    return filtered_query("""
        WITH DISTINCT i, y
        RETURN y.value AS year,
               count(i) AS incidents,
               CASE WHEN count(i.nkill) = 0 THEN null ELSE sum(i.nkill) END AS fatalities,
               count(i.nkill) AS known_fatality_records
        ORDER BY year
    """, **filters)


def get_monthly_trends(**filters):
    """Retrieve monthly counts for incidents linked to a complete Date."""

    return filtered_query("""
        MATCH (i)-[:OCCURRED_ON]->(d:Date)
        RETURN y.value AS year,
               d.value.month AS month,
               count(DISTINCT i) AS incidents
        ORDER BY year, month
    """, **filters)


# ==========================================
# 4. GEOGRAPHICAL ANALYSIS
# ==========================================

def get_regional_summary(**filters):
    """Retrieve historical incident counts by region."""

    return filtered_query("""
        WITH DISTINCT i, r
        RETURN r.name AS region,
               count(i) AS incidents,
               CASE WHEN count(i.nkill) = 0 THEN null ELSE sum(i.nkill) END AS fatalities,
               CASE WHEN count(i.nwound) = 0 THEN null ELSE sum(i.nwound) END AS wounded,
               count(i.nkill) AS known_fatality_records,
               count(i.nwound) AS known_injury_records
        ORDER BY region
    """, **filters)


def get_country_summary(**filters):
    """Retrieve historical incident counts by country."""

    return filtered_query("""
        RETURN c.name AS country,
               r.name AS region,
               count(DISTINCT i) AS incidents
        ORDER BY country
    """, **filters)


# ==========================================
# 5. GROUP ATTRIBUTION
# ==========================================

def get_attribution_summary(**filters):
    """Measure identified and unidentified attribution."""

    return filtered_query("""
        WITH DISTINCT i
        RETURN count(i) AS total_incidents,
               sum(
                   CASE WHEN EXISTS {
                       MATCH (:Group)-[:CARRIED_OUT]->(i)
                   }
                   THEN 1 ELSE 0 END
               ) AS identified,
               sum(
                   CASE WHEN EXISTS {
                       MATCH (:Group)-[:CARRIED_OUT]->(i)
                   }
                   THEN 0 ELSE 1 END
               ) AS unidentified
    """, **filters)


# ==========================================
# 6. HISTORICAL HUMAN IMPACT
# ==========================================

def get_casualty_summary(**filters):
    """Retrieve aggregate human impact and reporting coverage."""

    return filtered_query("""
        WITH DISTINCT i
        RETURN count(i) AS total_incidents,
               CASE WHEN count(i.nkill) = 0 THEN null ELSE sum(i.nkill) END AS reported_fatalities,
               CASE WHEN count(i.nwound) = 0 THEN null ELSE sum(i.nwound) END AS reported_injuries,
               avg(i.nkill) AS average_known_fatalities,
               avg(i.nwound) AS average_known_injuries,
               count(i.nkill) AS known_fatality_records,
               count(i.nwound) AS known_injury_records
    """, **filters)


# ==========================================
# 7. DATA QUALITY AND GOVERNANCE
# ==========================================

def get_data_quality(**filters):
    """Measure completeness of important data elements."""

    return filtered_query("""
        WITH DISTINCT i, city
        RETURN count(i) AS total_records,
               count(DISTINCT i.eventid) AS unique_event_ids,
               sum(CASE WHEN EXISTS {
                   MATCH (i)-[:OCCURRED_ON]->(:Date)
               } THEN 1 ELSE 0 END) AS complete_dates,
               count(i.location) AS valid_coordinates,
               count(i.nkill) AS known_fatalities,
               count(i.nwound) AS known_injuries,
               sum(
                   CASE WHEN city.name <> 'Unknown'
                   THEN 1 ELSE 0 END
               ) AS known_cities,
               sum(
                   CASE WHEN EXISTS {
                       MATCH (:Group)-[:CARRIED_OUT]->(i)
                   }
                   THEN 1 ELSE 0 END
               ) AS known_attribution
    """, **filters)


def get_database_inventory():
    """Retrieve live node and relationship counts."""

    nodes = run_query("""
        MATCH (n)
        RETURN labels(n)[0] AS node_label,
               count(n) AS total
        ORDER BY total DESC
    """)

    relationships = run_query("""
        MATCH ()-[r]->()
        RETURN type(r) AS relationship_type,
               count(r) AS total
        ORDER BY total DESC
    """)

    return {
        "nodes": nodes,
        "relationships": relationships,
    }


# ==========================================
# 8. ADDITIONAL DASHBOARD AGGREGATES
# ==========================================

def get_attribution_by_year(**filters):
    """Measure recorded attribution completeness by year."""
    return filtered_query("""
        WITH DISTINCT i, y
        WITH i, y, CASE WHEN EXISTS {
            MATCH (:Group)-[:CARRIED_OUT]->(i)
        } THEN 1 ELSE 0 END AS named
        RETURN y.value AS year, count(i) AS total_incidents,
               sum(named) AS identified, count(i) - sum(named) AS unidentified
        ORDER BY year
    """, **filters)

def get_attribution_by_region(**filters):
    """Measure recorded attribution completeness by region."""
    return filtered_query("""
        WITH DISTINCT i, r
        WITH i, r, CASE WHEN EXISTS {
            MATCH (:Group)-[:CARRIED_OUT]->(i)
        } THEN 1 ELSE 0 END AS named
        RETURN r.name AS region, count(i) AS total_incidents,
               sum(named) AS identified, count(i) - sum(named) AS unidentified
        ORDER BY region
    """, **filters)

def get_regional_trends(**filters):
    """Retrieve annual historical counts by region."""
    return filtered_query("""
        RETURN y.value AS year, r.name AS region,
               count(DISTINCT i) AS incidents
        ORDER BY year, region
    """, **filters)

def get_impact_by_year(**filters):
    """Retrieve reported annual human impact and measurement coverage."""
    return filtered_query("""
        WITH DISTINCT i, y
        RETURN y.value AS year, count(i) AS incidents,
               CASE WHEN count(i.nkill) = 0 THEN null ELSE sum(i.nkill) END AS fatalities,
               CASE WHEN count(i.nwound) = 0 THEN null ELSE sum(i.nwound) END AS wounded,
               count(i.nkill) AS known_fatality_records,
               count(i.nwound) AS known_injury_records
        ORDER BY year
    """, **filters)
