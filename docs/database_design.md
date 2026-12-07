# GTD Neo4j Database Design

Last updated: Dec 6, 2026 · Author: Jinkun Zhao

## Why this revision

The first version put every incident-level fact — including `year`, `month`, `day`, `date` — directly on the
Incident node. The professor's feedback: that overloads Incident with properties and forces every time-based
dashboard query to scan and filter Incident directly, instead of traversing a small, cheap dimension node.
The analysis plan shared with the BI teammate fixes the four analyses the schema must serve — temporal trends,
geographic hotspots, group/perpetrator analysis, casualty severity — and this revision adds the nodes and
relationships that those four need:

- **Year** and **Date** nodes replace the `year`/`month`/`day`/`date` properties on Incident, so "incidents in
  2014" is a one-hop match on `(y:Year {value: 2014})` instead of a property filter on 181,691 Incident nodes.
- **`ACTIVE_IN`** (Group → Country) is a precomputed aggregate edge, so "which countries has this group hit"
  is one hop instead of a 3-hop fan-out through every incident and city the group has touched.

Casualty severity needed no schema change: `nkill`, `nwound`, `nkillter`, `success` are per-incident facts, not
repeated dimension values, so they stay on Incident.

## Graph model

The Incident node sits at the centre; group, time, method, target, weapon and the City → Country → Region chain
hang off it, so any dashboard question is a short traversal.

```mermaid
graph LR
    G["Group<br/>3,536 named groups"] -- CARRIED_OUT --> I["Incident<br/>181,691 · key eventid"]
    G -- ACTIVE_IN --> CO["Country<br/>205 countries"]
    I -- USED_METHOD --> A["AttackType<br/>9 types"]
    I -- TARGETED --> T["TargetType<br/>22 types"]
    I -- USED_WEAPON --> W["WeaponType<br/>12 types"]
    I -- OCCURRED_IN --> C["City<br/>36,673+ cities"]
    C -- IN_COUNTRY --> CO
    CO -- IN_REGION --> R["Region<br/>12 regions"]
    I -- OCCURRED_IN_YEAR --> Y["Year<br/>47 years"]
    I -- OCCURRED_ON --> D["Date<br/>16,070 dates"]
    D -- IN_YEAR --> Y
    style I stroke-width:3px
```

Incidents with `gname` = "Unknown" have no `CARRIED_OUT` or `ACTIVE_IN` edge.

## Nodes

Ten node labels: one Incident node per row, plus lookup/dimension nodes for every repeated value so attacks can
be traversed by group, place, time, method, target and weapon — without filtering Incident properties directly.

| Label | Key (unique) | Properties | Source fields |
| --- | --- | --- | --- |
| Incident | `eventid` | `extended`, `success`, `suicide`, `nkill`, `nwound`, `nkillter`, `property`, `claimed`, `doubtterr`, `location` (point) | `eventid`, `extended`, `success`, `suicide`, `nkill`, `nwound`, `nkillter`, `property`, `claimed`, `doubtterr`, `latitude`, `longitude` |
| Year | `value` (int) | `value` | `iyear` |
| Date | `value` (Neo4j date) | `value` | `event_date` (only when month and day are both known) |
| Group | `name` | `name` | `gname` (named groups only) |
| City | `key` = country \| provstate \| city | `name`, `provstate` | `city`, `provstate`, `country_txt` |
| Country | `name` | `name`, `code` | `country_txt`, `country` |
| Region | `name` | `name`, `code` | `region_txt`, `region` |
| AttackType | `name` | `name`, `code` | `attacktype1_txt`, `attacktype1` |
| TargetType | `name` | `name`, `code` | `targtype1_txt`, `targtype1` |
| WeaponType | `name` | `name`, `code` | `weaptype1_txt`, `weaptype1` |

`location` is a Neo4j `point` set only when coordinates are valid. `year`/`month`/`day`/`date` no longer live on
Incident — read them off the `Year`/`Date` nodes an incident is linked to instead.

## Relationships

Eleven relationship types. Every Incident has exactly one `OCCURRED_IN`, `OCCURRED_IN_YEAR`, `USED_METHOD`,
`TARGETED`, `USED_WEAPON`; `CARRIED_OUT` and `OCCURRED_ON` are conditional.

| Relationship | From → To | Cardinality | Rule |
| --- | --- | --- | --- |
| `CARRIED_OUT` | Group → Incident | 0..1 per incident | Only when `gname` ≠ "Unknown" |
| `ACTIVE_IN` | Group → Country | one per (group, country) pair seen | Aggregate edge, not per-incident; only named groups |
| `OCCURRED_IN` | Incident → City | 1 per incident | Rows with no city link to an "Unknown" city of their country |
| `IN_COUNTRY` | City → Country | 1 per city | |
| `IN_REGION` | Country → Region | 1 per country | |
| `USED_METHOD` | Incident → AttackType | 1 per incident | Primary attack type only |
| `TARGETED` | Incident → TargetType | 1 per incident | Primary target type only |
| `USED_WEAPON` | Incident → WeaponType | 1 per incident | Primary weapon type only |
| `OCCURRED_IN_YEAR` | Incident → Year | 1 per incident | `iyear` is always present |
| `OCCURRED_ON` | Incident → Date | 0..1 per incident | Only when month and day are both known |
| `IN_YEAR` | Date → Year | 1 per date | |

## Design decisions from profiling

Each decision answers a number in [`profiling_report.md`](profiling_report.md) (181,691 rows, 135 columns).

| Profiling result | Design decision |
| --- | --- |
| `eventid`: 181,691 distinct, 0 duplicates | Safe as the Incident uniqueness constraint |
| 62 columns over 90% empty, 77 over 50% empty | Load only the 23 key fields; the rest stay in the raw CSV |
| `gname` = "Unknown" in 45.6% of incidents | No "Unknown" Group node: it would be a super-node with about 83,000 edges and distort group analysis; attribution = whether `CARRIED_OUT` exists |
| 3,536 named groups | One Group node each; aggregated once more to Country via `ACTIVE_IN` for "where does this group operate" queries |
| `property` has 21,386 codes of -9, `doubtterr` 13,784, `claimed` 1,474 (plus 36.4% missing) | -9 stored as null, not as a value |
| `nkill` missing 5.7%, `nwound` 9.0%, `nkillter` 36.9% | Missing stays null, never 0, so sums count known values only |
| `nkill` max 1,570, `nwound` max 8,191 | Kept: plausible for mass-casualty attacks; verify the top rows during cleansing |
| `imonth` = 0 in 20 rows, `iday` = 0 in 891 rows | Month or day set to null; a Date node (and `OCCURRED_ON` edge) is created only when both are known; every incident still gets a Year node via `OCCURRED_IN_YEAR`, since `iyear` is always present |
| 4,556 rows missing coordinates, 2 out of range | `location` point left null; these incidents stay in all non-map counts |
| 36,673 distinct city names, repeated across countries | City key combines country, province/state and city |
| "Unknown" category in attack type (4.0%), target type (3.2%), weapon type (8.3%) | Kept as an "Unknown" lookup node: a real category value and small in size |
| Weapon label "Vehicle (not to include vehicle-borne explosives…)" | Stored as name "Vehicle"; original label kept as `label` |
| No 1993 records | No `Year {value: 1993}` node; flagged on dashboard trend charts as a gap, not a zero |
| Time filters are the most common dashboard operation (analysis plan, temporal trends) | `year`/`month`/`day`/`date` promoted off Incident into `Year`/`Date` nodes, so filtering by year or date is a 1–2 hop match, not a property scan |
| "Which countries has this group hit" is a common group-analysis query (analysis plan, group analysis) | `ACTIVE_IN` precomputes Group → Country once, instead of re-deriving it through `CARRIED_OUT`→`OCCURRED_IN`→`IN_COUNTRY` every time |

## Constraints and indexes

Run these before loading (Neo4j 5 syntax); uniqueness constraints also create the lookup indexes that make `MERGE` fast.

```cypher
// Uniqueness constraints
CREATE CONSTRAINT incident_id IF NOT EXISTS FOR (i:Incident) REQUIRE i.eventid IS UNIQUE;
CREATE CONSTRAINT group_name IF NOT EXISTS FOR (g:Group) REQUIRE g.name IS UNIQUE;
CREATE CONSTRAINT city_key IF NOT EXISTS FOR (c:City) REQUIRE c.key IS UNIQUE;
CREATE CONSTRAINT country_name IF NOT EXISTS FOR (c:Country) REQUIRE c.name IS UNIQUE;
CREATE CONSTRAINT region_name IF NOT EXISTS FOR (r:Region) REQUIRE r.name IS UNIQUE;
CREATE CONSTRAINT attack_name IF NOT EXISTS FOR (a:AttackType) REQUIRE a.name IS UNIQUE;
CREATE CONSTRAINT target_name IF NOT EXISTS FOR (t:TargetType) REQUIRE t.name IS UNIQUE;
CREATE CONSTRAINT weapon_name IF NOT EXISTS FOR (w:WeaponType) REQUIRE w.name IS UNIQUE;
CREATE CONSTRAINT year_value IF NOT EXISTS FOR (y:Year) REQUIRE y.value IS UNIQUE;
CREATE CONSTRAINT date_value IF NOT EXISTS FOR (d:Date) REQUIRE d.value IS UNIQUE;

// Indexes for dashboard filters
CREATE INDEX incident_success IF NOT EXISTS FOR (i:Incident) ON (i.success);
CREATE POINT INDEX incident_location IF NOT EXISTS FOR (i:Incident) ON (i.location);
```

## Expected size

The Test Data Quality & Load Process task should match these counts.

| Element | Expected count | Basis |
| --- | --- | --- |
| Incident nodes | 181,691 | Rows in the clean file |
| Group nodes | 3,536 | Distinct named groups |
| City nodes | at least 36,673 | Distinct city names, split by country and province/state; exact after cleansing |
| Country nodes | 205 | Distinct `country_txt` |
| Region nodes | 12 | Distinct `region_txt` |
| AttackType / TargetType / WeaponType nodes | 9 / 22 / 12 | Distinct primary values |
| Year nodes | 47 | Distinct `iyear`, 1970–2017 (no 1993) |
| Date nodes | 16,070 | Distinct `event_date` where month and day are both known |
| `OCCURRED_IN`, `USED_METHOD`, `TARGETED`, `USED_WEAPON`, `OCCURRED_IN_YEAR` | 181,691 each | One per incident |
| `CARRIED_OUT` | approx. 98,800 | 54.4% of incidents have a named group |
| `OCCURRED_ON` | 180,800 | Incidents with both month and day known |
| `IN_YEAR` | 16,070 | One per Date node |
| `ACTIVE_IN` | 5,171 | Distinct (named group, country) pairs |
| `IN_COUNTRY` / `IN_REGION` | one per City / 205 | One parent each |

## Example queries

Grouped by the four analyses in the BI plan shared with the teammate, one query per chart type on that
analysis's "BI display" table, so each one maps directly to a chart to build. `sum()`/`avg()` in Cypher skip
nulls, so unknown casualties are not counted as zero.

### 1. Temporal trends

```cypher
// Line / area chart — incidents and fatalities by year
MATCH (y:Year)<-[:OCCURRED_IN_YEAR]-(i:Incident)
RETURN y.value AS year, count(i) AS incidents, sum(i.nkill) AS fatalities
ORDER BY year;

// Line chart — incidents by month, within a selected year
MATCH (y:Year {value: 2014})<-[:OCCURRED_IN_YEAR]-(i:Incident)-[:OCCURRED_ON]->(d:Date)
RETURN d.value.month AS month, count(i) AS incidents
ORDER BY month;

// Time range filter — incidents in a selected year range, for linking to other charts
MATCH (y:Year)<-[:OCCURRED_IN_YEAR]-(i:Incident)
WHERE y.value >= 2010 AND y.value <= 2014
RETURN y.value AS year, count(i) AS incidents
ORDER BY year;
```

### 2. Geographic hotspots

```cypher
// Heat map / bubble map — per-incident coordinates and severity
MATCH (i:Incident)
WHERE i.location IS NOT NULL
RETURN i.location.longitude AS lon, i.location.latitude AS lat, i.nkill AS fatalities
LIMIT 5000;

// Leaderboard (bar chart) — ranking countries by incident count
MATCH (i:Incident)-[:OCCURRED_IN]->(:City)-[:IN_COUNTRY]->(c:Country)
RETURN c.name AS country, count(i) AS incidents
ORDER BY incidents DESC LIMIT 10;

// Region comparison dashboard — key metrics side by side
MATCH (i:Incident)-[:OCCURRED_IN]->(:City)-[:IN_COUNTRY]->(:Country)-[:IN_REGION]->(r:Region)
RETURN r.name AS region, count(i) AS incidents, sum(i.nkill) AS fatalities, sum(i.nwound) AS wounded
ORDER BY fatalities DESC;

// Attack methods by region
MATCH (r:Region)<-[:IN_REGION]-(:Country)<-[:IN_COUNTRY]-(:City)<-[:OCCURRED_IN]-(i:Incident)-[:USED_METHOD]->(a:AttackType)
RETURN r.name AS region, a.name AS attack_type, count(i) AS incidents
ORDER BY region, incidents DESC;
```

### 3. Group / perpetrator analysis

```cypher
// Top 10 leaderboard — most active groups
MATCH (g:Group)-[:CARRIED_OUT]->(i:Incident)
RETURN g.name AS group_name, count(i) AS incidents
ORDER BY incidents DESC LIMIT 10;

// Cross-tab heatmap — group x country (single hop via ACTIVE_IN)
MATCH (g:Group)-[:ACTIVE_IN]->(c:Country)
RETURN g.name AS group_name, c.name AS country;

// Cross-tab heatmap — group x year
MATCH (g:Group)-[:CARRIED_OUT]->(i:Incident)-[:OCCURRED_IN_YEAR]->(y:Year)
RETURN g.name AS group_name, y.value AS year, count(i) AS incidents
ORDER BY group_name, year;

// Sankey / funnel — group -> attack type -> target type
MATCH (g:Group)-[:CARRIED_OUT]->(i:Incident)-[:USED_METHOD]->(a:AttackType)
MATCH (i)-[:TARGETED]->(t:TargetType)
RETURN g.name AS group_name, a.name AS attack_type, t.name AS target_type, count(i) AS incidents
ORDER BY group_name, incidents DESC;
```

### 4. Casualty severity

```cypher
// Scatter plot — killed vs. wounded per incident
MATCH (i:Incident)
WHERE i.nkill IS NOT NULL AND i.nwound IS NOT NULL
RETURN i.eventid AS eventid, i.nkill AS killed, i.nwound AS wounded
LIMIT 5000;

// Grouped bar chart / box plot — casualties by weapon type
MATCH (i:Incident)-[:USED_WEAPON]->(w:WeaponType)
RETURN w.name AS weapon, count(i) AS incidents, sum(i.nkill) AS fatalities, sum(i.nwound) AS wounded
ORDER BY fatalities DESC;

// KPI cards — overall totals
MATCH (i:Incident)
RETURN count(i) AS total_incidents, sum(i.nkill) AS total_killed, sum(i.nwound) AS total_wounded,
       avg(i.nkill) AS avg_killed_per_incident;
```

### Cross-cutting

```cypher
// Attribution rate — share of incidents with a named group
MATCH (i:Incident)
RETURN avg(CASE WHEN EXISTS { (i)<-[:CARRIED_OUT]-() } THEN 1.0 ELSE 0.0 END) AS attribution_rate;
```
