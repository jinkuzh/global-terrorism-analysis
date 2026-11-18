# GTD Neo4j Database Design

Last updated: Nov 18, 2026 · Author: Jinkun Zhao

## Graph model

The Incident node sits at the centre; group, method, target, weapon and the City → Country → Region chain hang off it, so any dashboard question is a short traversal.

```mermaid
graph LR
    G["Group<br/>3,536 named groups"] -- CARRIED_OUT --> I["Incident<br/>181,691 · key eventid"]
    I -- USED_METHOD --> A["AttackType<br/>9 types"]
    I -- TARGETED --> T["TargetType<br/>22 types"]
    I -- USED_WEAPON --> W["WeaponType<br/>12 types"]
    I -- OCCURRED_IN --> C["City<br/>36,673+ cities"]
    C -- IN_COUNTRY --> CO["Country<br/>205 countries"]
    CO -- IN_REGION --> R["Region<br/>12 regions"]
    style I stroke-width:3px
```

Incidents with `gname` = "Unknown" have no `CARRIED_OUT` edge.

## Nodes

Eight node labels: one Incident node per row, plus lookup nodes for every repeated value so attacks can be traversed by group, place, method, target and weapon.

| Label | Key (unique) | Properties | Source fields |
| --- | --- | --- | --- |
| Incident | `eventid` | `year`, `month`, `day`, `date`, `extended`, `success`, `suicide`, `nkill`, `nwound`, `nkillter`, `property`, `claimed`, `doubtterr`, `location` (point) | `eventid`, `iyear`, `imonth`, `iday`, `extended`, `success`, `suicide`, `nkill`, `nwound`, `nkillter`, `property`, `claimed`, `doubtterr`, `latitude`, `longitude` |
| Group | `name` | `name` | `gname` (named groups only) |
| City | `key` = country \| provstate \| city | `name`, `provstate` | `city`, `provstate`, `country_txt` |
| Country | `name` | `name`, `code` | `country_txt`, `country` |
| Region | `name` | `name`, `code` | `region_txt`, `region` |
| AttackType | `name` | `name`, `code` | `attacktype1_txt`, `attacktype1` |
| TargetType | `name` | `name`, `code` | `targtype1_txt`, `targtype1` |
| WeaponType | `name` | `name`, `code` | `weaptype1_txt`, `weaptype1` |

`date` is a Neo4j `date` set only when month and day are both known; `location` is a Neo4j `point` set only when coordinates are valid.

## Relationships

Seven relationship types; every Incident has exactly one of each except `CARRIED_OUT`, which exists only when the group is named.

| Relationship | From → To | Cardinality | Rule |
| --- | --- | --- | --- |
| `CARRIED_OUT` | Group → Incident | 0..1 per incident | Only when `gname` ≠ "Unknown" |
| `OCCURRED_IN` | Incident → City | 1 per incident | Rows with no city link to an "Unknown" city of their country |
| `IN_COUNTRY` | City → Country | 1 per city | |
| `IN_REGION` | Country → Region | 1 per country | |
| `USED_METHOD` | Incident → AttackType | 1 per incident | Primary attack type only |
| `TARGETED` | Incident → TargetType | 1 per incident | Primary target type only |
| `USED_WEAPON` | Incident → WeaponType | 1 per incident | Primary weapon type only |

## Design decisions from profiling

Each decision answers a number in [`profiling_report.md`](profiling_report.md) (181,691 rows, 135 columns).

| Profiling result | Design decision |
| --- | --- |
| `eventid`: 181,691 distinct, 0 duplicates | Safe as the Incident uniqueness constraint |
| 62 columns over 90% empty, 77 over 50% empty | Load only the 23 key fields; the rest stay in the raw CSV |
| `gname` = "Unknown" in 45.6% of incidents | No "Unknown" Group node: it would be a super-node with about 83,000 edges and distort group analysis; attribution = whether `CARRIED_OUT` exists |
| 3,536 named groups | One Group node each |
| `property` has 21,386 codes of -9, `doubtterr` 13,784, `claimed` 1,474 (plus 36.4% missing) | -9 stored as null, not as a value |
| `nkill` missing 5.7%, `nwound` 9.0%, `nkillter` 36.9% | Missing stays null, never 0, so sums count known values only |
| `nkill` max 1,570, `nwound` max 8,191 | Kept: plausible for mass-casualty attacks; verify the top rows during cleansing |
| `imonth` = 0 in 20 rows, `iday` = 0 in 891 rows | Month or day set to null; `date` built only when both are known; `year` always present |
| 4,556 rows missing coordinates, 2 out of range | `location` point left null; these incidents stay in all non-map counts |
| 36,673 distinct city names, repeated across countries | City key combines country, province/state and city |
| "Unknown" category in attack type (4.0%), target type (3.2%), weapon type (8.3%) | Kept as an "Unknown" lookup node: a real category value and small in size |
| Weapon label "Vehicle (not to include vehicle-borne explosives…)" | Stored as name "Vehicle"; original label kept as `label` |
| No 1993 records | No action in the model; flagged on dashboard trend charts |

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

// Indexes for dashboard filters
CREATE INDEX incident_year IF NOT EXISTS FOR (i:Incident) ON (i.year);
CREATE INDEX incident_success IF NOT EXISTS FOR (i:Incident) ON (i.success);
CREATE POINT INDEX incident_location IF NOT EXISTS FOR (i:Incident) ON (i.location);
```

## Expected size

The Test Data Quality & Load Process task should match these counts; the graph holds about 220,000 nodes and 860,000 relationships.

| Element | Expected count | Basis |
| --- | --- | --- |
| Incident nodes | 181,691 | Rows in the clean file |
| Group nodes | 3,536 | Distinct named groups |
| City nodes | at least 36,673 | Distinct city names, split by country and province/state; exact after cleansing |
| Country nodes | 205 | Distinct `country_txt` |
| Region nodes | 12 | Distinct `region_txt` |
| AttackType / TargetType / WeaponType nodes | 9 / 22 / 12 | Distinct primary values |
| `OCCURRED_IN`, `USED_METHOD`, `TARGETED`, `USED_WEAPON` | 181,691 each | One per incident |
| `CARRIED_OUT` | approx. 98,800 | 54.4% of incidents have a named group |
| `IN_COUNTRY` / `IN_REGION` | one per City / 205 | One parent each |

## Example queries

The model answers each dashboard question with one traversal; `sum()` in Cypher skips nulls, so unknown casualties are not counted as zero.

```cypher
// 1. Incidents and fatalities by year
MATCH (i:Incident)
RETURN i.year AS year, count(*) AS incidents, sum(i.nkill) AS fatalities
ORDER BY year;

// 2. Top 10 groups by fatalities
MATCH (g:Group)-[:CARRIED_OUT]->(i:Incident)
RETURN g.name AS group_name, count(i) AS incidents, sum(i.nkill) AS fatalities
ORDER BY fatalities DESC LIMIT 10;

// 3. Attack methods by region
MATCH (r:Region)<-[:IN_REGION]-(:Country)<-[:IN_COUNTRY]-(:City)<-[:OCCURRED_IN]-(i:Incident)-[:USED_METHOD]->(a:AttackType)
RETURN r.name AS region, a.name AS attack_type, count(i) AS incidents
ORDER BY region, incidents DESC;

// 4. Groups active in the most countries
MATCH (g:Group)-[:CARRIED_OUT]->(:Incident)-[:OCCURRED_IN]->(:City)-[:IN_COUNTRY]->(c:Country)
RETURN g.name AS group_name, count(DISTINCT c) AS countries
ORDER BY countries DESC LIMIT 10;

// 5. Attribution rate
MATCH (i:Incident)
RETURN avg(CASE WHEN EXISTS { (i)<-[:CARRIED_OUT]-() } THEN 1.0 ELSE 0.0 END) AS attribution_rate;
```
