"""GTD Analytics - Incident Search.

Paginated historical reference records with optional classification filters.
Only broad source classifications are displayed; detailed narratives, exact
attack times, equipment specifications and individual casualty counts are not
part of the reference table. Queries are read-only and parameterized.
"""

import streamlit as st

from .connection import run_query
from .queries import get_filter_options
from .styles import page_header, section_header

PAGE_SIZE = 25
MIN_CATEGORY_COUNT = 20

# Fixed schema identifiers, never supplied by the user.
CLASSIFICATIONS = (
    ("Weapon Type", "WeaponType", "weapons", "w"),
    ("Attack Type", "AttackType", "attacks", "a"),
    ("Target Type", "TargetType", "targets", "t"),
)

# All result queries use precisely the same search scope.
# Each Incident has one primary classification in each of these dimensions.
SEARCH_SCOPE = """
MATCH (y:Year)<-[:OCCURRED_IN_YEAR]-(i:Incident)
MATCH (i)-[:OCCURRED_IN]->(city:City)
      -[:IN_COUNTRY]->(c:Country)-[:IN_REGION]->(r:Region)
MATCH (i)-[:USED_WEAPON]->(w:WeaponType)
MATCH (i)-[:USED_METHOD]->(a:AttackType)
MATCH (i)-[:TARGETED]->(t:TargetType)
WHERE (size($years) = 0 OR y.value IN $years)
  AND (size($regions) = 0 OR r.name IN $regions)
  AND (size($countries) = 0 OR c.name IN $countries)
  AND (size($cities) = 0 OR city.key IN $cities)
  AND ($eventid IS NULL OR i.eventid = $eventid)
  AND (size($weapons) = 0 OR w.name IN $weapons)
  AND (size($attacks) = 0 OR a.name IN $attacks)
  AND (size($targets) = 0 OR t.name IN $targets)
"""


def default_parameters():
    return {
        "years": [], "regions": [], "countries": [], "cities": [],
        "eventid": None, "weapons": [], "attacks": [], "targets": [],
    }


def applied_parameters():
    """Support sessions saved by older versions of Incident Search."""
    parameters = default_parameters()
    old = st.session_state.get("is_applied", {})
    old_classes = st.session_state.get("is_class_applied", {})
    for _, label, parameter, _ in CLASSIFICATIONS:
        if parameter not in old:
            parameters[parameter] = list(old_classes.get(label, []))
    parameters.update({k: old[k] for k in parameters if k in old})
    return parameters


def reset_search():
    for key in list(st.session_state.keys()):
        if key.startswith("is_"):
            del st.session_state[key]


def retain_valid(key, options):
    if key in st.session_state:
        valid = set(options)
        cleaned = [v for v in st.session_state[key] if v in valid]
        if cleaned != st.session_state[key]:
            st.session_state[key] = cleaned


def set_selection(key, values):
    st.session_state[key] = list(values)


def change_page(delta):
    st.session_state["is_page"] = int(st.session_state.get("is_page", 1)) + delta


def get_city_options(countries):
    if not countries:
        return {}
    data = run_query("""
        MATCH (city:City)-[:IN_COUNTRY]->(c:Country)
        WHERE c.name IN $countries
        RETURN city.key AS city_key, city.name AS city_name,
               city.provstate AS province, c.name AS country
        ORDER BY city_name, country, province, city_key
        """, {"countries": countries})
    return {
        row.city_key: f"{row.city_name} — {row.province or 'Unknown'}, {row.country}"
        for row in data.itertuples(index=False)
    }


def count_records(parameters):
    result = run_query(SEARCH_SCOPE + """
        RETURN count(DISTINCT i) AS total
        """, parameters)
    return int(result.iloc[0]["total"])


def fetch_records(parameters, page):
    return run_query(SEARCH_SCOPE + """
        WITH DISTINCT i, y, c, r, city, w, a, t
        ORDER BY i.eventid
        SKIP $offset LIMIT $page_size
        RETURN i.eventid AS event_id,
               y.value AS year,
               c.name AS country,
               r.name AS region,
               city.name AS city_name,
               w.name AS weapon_type,
               a.name AS attack_type,
               t.name AS target_type
        ORDER BY event_id
        """, {**parameters, "offset": (page - 1) * PAGE_SIZE,
               "page_size": PAGE_SIZE})


def fetch_classification_summary(parameters, variable):
    """Summarize the same matching population, with sparse categories omitted."""
    if variable not in {"w", "a", "t"}:
        raise ValueError("Invalid classification dimension")
    return run_query(SEARCH_SCOPE + f"""
        WITH {variable}.name AS category, count(DISTINCT i) AS incidents
        WHERE incidents >= $minimum
        RETURN category, incidents
        ORDER BY category
        """, {**parameters, "minimum": MIN_CATEGORY_COUNT})


def render_classification_controls(applied):
    selections = {}
    for title, label, parameter, _ in CLASSIFICATIONS:
        data = run_query(f"""
            MATCH (n:{label})
            RETURN DISTINCT n.name AS category
            ORDER BY category
            """)
        choices = data["category"].dropna().tolist()
        key = f"is_{label}"
        st.session_state.setdefault(key, list(applied[parameter]))
        retain_valid(key, choices)
        selections[parameter] = st.multiselect(
            title, choices, key=key, placeholder="All categories"
        )
        all_col, clear_col, _ = st.columns([1, 1, 2])
        all_col.button("Select All", key=key + "_all",
                       on_click=set_selection, args=(key, choices))
        clear_col.button("Clear", key=key + "_clear",
                         on_click=set_selection, args=(key, []))
    return selections


def render_search_controls():
    options = get_filter_options()
    locations = options["locations"]
    section_header("Search Records")
    st.caption("All filters are optional. Empty selections mean All. "
               "Multiple values within a field are OR conditions; "
               "different fields are combined with AND.")

    applied = applied_parameters()
    for name in ("years", "regions", "countries", "cities"):
        st.session_state.setdefault("is_" + name, list(applied[name]))
    st.session_state.setdefault("is_eventid", str(applied["eventid"] or ""))
    event_text = st.text_input("Incident ID", key="is_eventid",
                               placeholder="Optional 12-digit Event ID").strip()

    left, right = st.columns(2)
    with left:
        years = st.multiselect("Year", sorted(int(y) for y in options["years"]),
                               key="is_years", placeholder="All years")
    with right:
        regions = st.multiselect("Region", options["regions"],
                                 key="is_regions", placeholder="All regions")
    available = locations[locations["region"].isin(regions)] if regions else locations
    country_options = sorted(available["country"].unique().tolist())
    retain_valid("is_countries", country_options)
    with left:
        countries = st.multiselect("Country / Territory", country_options,
                                   key="is_countries", placeholder="All countries")
    city_options = get_city_options(countries)
    retain_valid("is_cities", city_options)
    with right:
        cities = st.multiselect("City", list(city_options),
                                format_func=city_options.__getitem__, key="is_cities",
                                placeholder="All cities" if countries else "Select a country first",
                                disabled=not countries)

    st.divider()
    st.markdown("**Classification Filters**")
    st.caption("These filters use the recorded primary classifications and apply to both the reference table and summaries.")
    selections = render_classification_controls(applied)

    reset_col, search_col = st.columns([1, 2])
    reset_col.button("Reset Filters", on_click=reset_search,
                     key="is_reset", width="stretch")
    submitted = search_col.button("Search Records", type="primary",
                                  width="stretch", key="is_search")
    if submitted:
        if event_text and not (event_text.isascii() and event_text.isdigit()
                               and len(event_text) == 12):
            st.warning("Enter a valid 12-digit Incident ID or leave it empty.")
        else:
            st.session_state["is_applied"] = {
                "years": sorted(years), "regions": sorted(regions),
                "countries": sorted(countries), "cities": sorted(cities),
                "eventid": int(event_text) if event_text else None,
                **{key: sorted(values) for key, values in selections.items()},
            }
            st.session_state.pop("is_class_applied", None)
            st.session_state["is_page"] = 1
    applied = applied_parameters()
    st.caption("Results reflect the last submitted search. Press Search Records after changing selections.")
    return applied


def render_applied_filters(parameters):
    labels = {
        "years": "Year", "regions": "Region", "countries": "Country",
        "weapons": "Weapon Type", "attacks": "Attack Type", "targets": "Target Type",
    }
    parts = []
    for key, label in labels.items():
        if parameters[key]:
            parts.append(f"{label}: {', '.join(map(str, parameters[key]))}")
    if parameters["cities"]:
        parts.append(f"City: {len(parameters['cities'])} selected")
    if parameters["eventid"] is not None:
        parts.append(f"Event ID: {parameters['eventid']}")
    st.caption("Applied filters: " + ("; ".join(parts) if parts else "All records"))


def render_records(parameters, total):
    st.metric("Matching Records", f"{total:,}")
    render_applied_filters(parameters)
    if not total:
        st.info("No records match the applied search conditions.")
        return
    total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    page = min(max(int(st.session_state.get("is_page", 1)), 1), total_pages)
    st.session_state["is_page"] = page
    previous, selector, following = st.columns([1, 2, 1])
    previous.button("Previous", disabled=page == 1, on_click=change_page,
                    args=(-1,), width="stretch", key="is_previous")
    page = int(selector.number_input(f"Page (1–{total_pages:,})", min_value=1,
                                    max_value=total_pages, step=1, key="is_page"))
    following.button("Next", disabled=page == total_pages, on_click=change_page,
                     args=(1,), width="stretch", key="is_next")
    records = fetch_records(parameters, page).copy()
    if records.empty:
        st.info("No records on this page. Try searching again.")
        return
    records["event_id"] = records["event_id"].astype(str)
    for column in ("country", "region", "city_name", "weapon_type", "attack_type", "target_type"):
        records[column] = records[column].fillna("Unknown")
    display = records.rename(columns={
        "event_id": "Event ID", "year": "Year", "country": "Country / Territory",
        "region": "Region", "city_name": "City", "weapon_type": "Primary Weapon Type",
        "attack_type": "Primary Attack Type", "target_type": "Primary Target Type",
    })
    first = (page - 1) * PAGE_SIZE + 1
    st.caption(f"Showing {first:,}–{first + len(display) - 1:,} of {total:,} records. Ordered by Event ID.")
    st.dataframe(display, hide_index=True, width="stretch")
    st.download_button("Download Current Page (CSV)", data=display.to_csv(index=False),
                       file_name=f"gtd_incident_reference_page_{page}.csv", mime="text/csv",
                       key="is_download")
    st.caption("The table contains historical year and broad primary classifications, not detailed incident narratives, exact attack times, equipment specifications or individual casualty counts. Unknown categories remain visible.")


def render_classifications(parameters, total):
    section_header("Aggregate Classification Analysis")
    st.caption("Summaries use the same applied search scope as the reference table.")
    if total < MIN_CATEGORY_COUNT:
        st.info(f"At least {MIN_CATEGORY_COUNT} matching records are needed for aggregate summaries.")
        return
    for title, _, _, variable in CLASSIFICATIONS:
        data = fetch_classification_summary(parameters, variable)
        st.markdown(f"**{title} — Historical Aggregate**")
        if data.empty:
            st.info("No categories meet the reporting threshold in this scope.")
        else:
            display = data.copy()
            display["share_pct"] = (display["incidents"] / total * 100).round(2)
            st.dataframe(display.rename(columns={"category": title,
                "incidents": "Recorded Incidents", "share_pct": "Share of Matching Records (%)"}),
                hide_index=True, width="stretch")
    st.caption(f"Categories with fewer than {MIN_CATEGORY_COUNT} records are omitted from summaries; displayed shares may not sum to 100%. Counts represent recorded primary classifications, not numbers of weapons.")


def render_incident_search(filters=None):
    page_header("Incident Search", "Browse historical reference records and primary classifications.")
    parameters = render_search_controls()
    total = count_records(parameters)
    st.divider()
    render_records(parameters, total)
    st.divider()
    render_classifications(parameters, total)
