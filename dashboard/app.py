"""
GTD Analytics - Main Dashboard Application

Integrates Neo4j connectivity, analytical queries,
interactive filters, navigation, visualization,
historical reference lookup, and report exports.
"""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from dashboard.styles import (
    apply_styles,
    page_header,
    section_header,
    dashboard_footer,
)

from dashboard.filters import render_filters

from dashboard.connection import run_query

from dashboard.queries import (
    FILTERED_INCIDENTS,
    filtered_query,
    get_overview,
    get_yearly_trends,
    get_regional_summary,
    get_data_quality,
)

from dashboard.visualizations import (
    line_chart,
    bar_chart,
    completeness_chart,
)

from dashboard.temporal import render_temporal
from dashboard.geographic import render_geographic
from dashboard.attribution import render_attribution
from dashboard.casualties import render_casualties
from dashboard.governance import render_governance

from dashboard.exports import render_exports
from dashboard.incident_search import render_incident_search


MIN_CATEGORY_COUNT = 20


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="GTD Analytics",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_styles()


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

PAGES = (
    "Executive Overview",
    "Temporal Trends",
    "Geographic Analysis",
    "Group Attribution",
    "Casualty Analysis",
    "Data Governance",
    "Incident Search",
)

if st.session_state.get("active_page") not in PAGES:
    st.session_state["active_page"] = PAGES[0]


def select_page(name):
    """Update the active analytical page."""

    st.session_state["active_page"] = name


with st.sidebar:

    st.markdown(
        """
        <div class="gtd-brand">
            <div class="gtd-brand-title">
                GTD Analytics
            </div>
            <div class="gtd-brand-subtitle">
                Historical Research &amp; Analytics Platform
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    st.markdown(
        '<div class="gtd-section-label">'
        'Analysis Sections</div>',
        unsafe_allow_html=True,
    )

    with st.container(
        key="analysis_navigation",
        gap="small",
    ):

        for index, name in enumerate(PAGES):

            st.button(
                name,
                key=f"analysis_nav_{index}",
                type=(
                    "primary"
                    if st.session_state["active_page"] == name
                    else "secondary"
                ),
                width="stretch",
                on_click=select_page,
                args=(name,),
            )


page = st.session_state["active_page"]


# ==========================================
# GLOBAL FILTERS
# ==========================================

try:

    if page == "Incident Search":
        filters = {}
        st.sidebar.info(
            "Incident Search uses independent "
            "filters on the main page."
        )
    else:
        filters = render_filters()

except Exception as error:

    st.error(
        "Unable to retrieve dashboard filters. "
        "Ensure Neo4j is running and .env is configured. "
        f"Error type: {type(error).__name__}"
    )

    st.stop()


# ==========================================
# PRIMARY WEAPON CATEGORY QUERY
# ==========================================

def get_weapon_distribution(filters):
    """Retrieve aggregated primary category counts."""

    return filtered_query(
        """
        WITH DISTINCT i

        OPTIONAL MATCH
            (i)-[:USED_WEAPON]->(w:WeaponType)

        RETURN coalesce(w.name, 'Unknown')
               AS weapon_category,
               count(DISTINCT i) AS incidents

        ORDER BY weapon_category
        """,
        **filters,
    )


def prepare_weapon_distribution(data, total):
    """Combine sparse categories and calculate shares."""

    if data.empty or total == 0:
        return pd.DataFrame(
            columns=[
                "weapon_category",
                "incidents",
                "share_pct",
            ]
        )

    data = data.copy()

    data["incidents"] = (
        data["incidents"].astype(int)
    )

    common = data.loc[
        data["incidents"] >= MIN_CATEGORY_COUNT
    ].copy()

    other = int(
        data.loc[
            data["incidents"] < MIN_CATEGORY_COUNT,
            "incidents",
        ].sum()
    )

    if other:

        common = pd.concat(
            [
                common,
                pd.DataFrame([
                    {
                        "weapon_category":
                            "Other low-count categories",
                        "incidents": other,
                    }
                ]),
            ],
            ignore_index=True,
        )

    common["share_pct"] = (
        common["incidents"] / total * 100
    ).round(2)

    return (
        common.sort_values(
            ["incidents", "weapon_category"],
            ascending=[False, True],
        )
        .reset_index(drop=True)
    )


# ==========================================
# WEAPON CATEGORY VISUALIZATION
# ==========================================

def render_weapon_distribution(filters, total):
    """Display historical primary category distribution."""

    section_header(
        "Primary Weapon Category Distribution",
        "Compare broad primary categories recorded "
        "within the selected historical scope."
    )

    if total < MIN_CATEGORY_COUNT:

        st.info(
            "The selected scope contains insufficient "
            "records for a category-level comparison."
        )

        return pd.DataFrame()

    raw = get_weapon_distribution(filters)

    if raw.empty:

        st.info(
            "No primary category information is available."
        )

        return pd.DataFrame()

    if int(raw["incidents"].sum()) != total:

        st.warning(
            "Category totals do not reconcile with "
            "the selected incident count. "
            "Review database relationship integrity."
        )

        return pd.DataFrame()

    data = prepare_weapon_distribution(
        raw,
        total,
    )

    if data.empty:
        return data

    left, right = st.columns([3, 2])

    with left:

        chart_data = data.sort_values(
            "incidents",
            ascending=True,
        )

        figure = bar_chart(
            chart_data,
            x="incidents",
            y="weapon_category",
            title="Recorded Primary Categories",
            x_label="Recorded Incidents",
            y_label="Primary Category",
            horizontal=True,
        )

        figure.update_layout(
            height=max(
                400,
                len(chart_data) * 32 + 110,
            )
        )

        figure.update_traces(
            text=chart_data["share_pct"].map(
                lambda value: f"{value:.1f}%"
            ),
            textposition="auto",
        )

        st.plotly_chart(
            figure,
            width="stretch",
            key="overview_weapon_distribution",
        )

    with right:

        section_header("Category Summary")

        st.dataframe(
            data.rename(columns={
                "weapon_category": "Primary Category",
                "incidents": "Incident Count",
                "share_pct": "Share (%)",
            }),
            hide_index=True,
            width="stretch",
            column_config={
                "Incident Count":
                    st.column_config.NumberColumn(
                        format="%d"
                    ),
                "Share (%)":
                    st.column_config.NumberColumn(
                        format="%.2f%%"
                    ),
            },
        )

    st.caption(
        "Each incident contributes its recorded primary "
        "category, not the number of weapons used. "
        "Categories containing fewer than 20 records "
        "are combined. Unknown classifications are "
        "not treated as confirmed weapon usage."
    )

    return data


# ==========================================
# DYNAMIC KEY FINDINGS
# ==========================================

def render_overview_findings(
    yearly,
    weapon_data,
    quality,
    total,
):

    section_header(
        "Key Findings",
        "Summary of meaningful patterns and "
        "reporting limitations in the selected scope."
    )

    # Calculate consecutive annual changes.
    annual = yearly[
        ["year", "incidents"]
    ].copy()

    annual["previous"] = (
        annual["incidents"].shift(1)
    )

    annual["change"] = (
        annual["incidents"]
        - annual["previous"]
    )

    # Missing source years remain unavailable.
    changes = annual.dropna(
        subset=["change"]
    )

    increases = changes.loc[
        changes["change"] > 0
    ]

    decreases = changes.loc[
        changes["change"] < 0
    ]

    left, right = st.columns(2)

    with left:

        st.markdown("**Largest Annual Increase**")

        if increases.empty:

            st.write(
                "No increase is available for comparison."
            )

        else:

            row = increases.loc[
                increases["change"].idxmax()
            ]

            year = int(row["year"])

            st.metric(
                f"{year - 1} to {year}",
                f"+{int(row['change']):,}",
            )

            if row["previous"] > 0:

                percentage = (
                    row["change"]
                    / row["previous"]
                    * 100
                )

                st.caption(
                    f"{percentage:+.1f}% compared "
                    "with the previous year."
                )

            else:

                st.caption(
                    "Percentage change is unavailable "
                    "because the previous count was zero."
                )

    with right:

        st.markdown("**Largest Annual Decrease**")

        if decreases.empty:

            st.write(
                "No decrease is available for comparison."
            )

        else:

            row = decreases.loc[
                decreases["change"].idxmin()
            ]

            year = int(row["year"])

            st.metric(
                f"{year - 1} to {year}",
                f"{int(row['change']):,}",
            )

            if row["previous"] > 0:

                percentage = (
                    row["change"]
                    / row["previous"]
                    * 100
                )

                st.caption(
                    f"{percentage:+.1f}% compared "
                    "with the previous year."
                )

    # Summarize the published category distribution.
    if not weapon_data.empty:

        known = weapon_data.loc[
            ~weapon_data["weapon_category"].isin([
                "Unknown",
                "Other low-count categories",
            ])
        ]

        if not known.empty:

            maximum = known["incidents"].max()

            leaders = known.loc[
                known["incidents"] == maximum
            ]

            names = ", ".join(
                leaders["weapon_category"].tolist()
            )

            share = float(
                leaders.iloc[0]["share_pct"]
            )

            st.write(
                "**Most Frequently Recorded Known "
                "Primary Category:** "
                f"{names} — {share:.2f}% "
                "of selected records per category."
            )

    # Explain missing attribution dynamically.
    unknown_attribution = (
        total - int(quality["known_attribution"])
    )

    st.write(
        "**Attribution Limitation:** "
        f"{unknown_attribution:,} records "
        f"({unknown_attribution / total:.2%}) "
        "have unidentified attribution. Named-group "
        "statistics therefore represent only part "
        "of the selected dataset."
    )

    missing_fatalities = (
        total - int(quality["known_fatalities"])
    )

    missing_injuries = (
        total - int(quality["known_injuries"])
    )

    st.write(
        "**Casualty Reporting Limitation:** "
        f"{missing_fatalities / total:.2%} "
        "of records have missing fatality information, "
        f"and {missing_injuries / total:.2%} "
        "have missing injury information. "
        "Unknown values are not equivalent to zero."
    )

    st.caption(
        "These findings describe recorded historical "
        "patterns. They do not establish causation. "
        "Comparisons across missing 1993 coverage "
        "are excluded."
    )


# ==========================================
# INCIDENT RECORD REFERENCE
# ==========================================

def lookup_incident(eventid, filters):
    """Retrieve reference metadata for a known Event ID."""

    return run_query(
        FILTERED_INCIDENTS + """
        AND i.eventid = $eventid

        RETURN y.value AS year,
               c.name AS country,
               r.name AS region,

               EXISTS {
                   MATCH (i)-[:OCCURRED_ON]->(:Date)
               } AS complete_date,

               city.name <> 'Unknown'
                   AS known_city,

               EXISTS {
                   MATCH (:Group)-[:CARRIED_OUT]->(i)
               } AS known_attribution,

               i.nkill IS NOT NULL
                   AS fatality_available,

               i.nwound IS NOT NULL
                   AS injury_available

        LIMIT 1
        """,
        {
            **filters,
            "eventid": eventid,
        },
    )


def render_incident_reference(filters):
    """Provide historical record reference lookup."""

    section_header(
        "Incident Records",
        "Look up a historical GTD record "
        "within the selected analytical scope."
    )

    eventid = st.text_input(
        "GTD Event ID",
        placeholder="Enter a 12-digit source identifier",
        key="overview_eventid",
    ).strip()

    if not eventid:

        st.caption(
            "Enter a known Event ID and press Enter "
            "to review its available reference metadata."
        )

        return

    if not (
        eventid.isascii()
        and eventid.isdigit()
        and len(eventid) == 12
    ):

        st.warning(
            "Please enter a valid 12-digit Event ID."
        )

        return

    result = lookup_incident(
        int(eventid),
        filters,
    )

    if result.empty:

        st.info(
            "No matching record was found within "
            "the selected analytical scope."
        )

        return

    row = result.iloc[0]

    st.success("Matching historical record found.")

    left, middle, right = st.columns(3)

    left.metric(
        "Historical Year",
        str(int(row["year"])),
    )

    middle.metric(
        "Country / Territory",
        str(row["country"]),
    )

    right.metric(
        "Region",
        str(row["region"]),
    )

    fields = {
        "Complete Calendar Date":
            "complete_date",
        "Known City":
            "known_city",
        "Named Attribution":
            "known_attribution",
        "Fatality Information":
            "fatality_available",
        "Injury Information":
            "injury_available",
    }

    details = pd.DataFrame([
        {
            "Data Element": label,
            "Availability": (
                "Available"
                if pd.notna(row[column])
                and bool(row[column])
                else "Unavailable"
            ),
        }
        for label, column in fields.items()
    ])

    st.dataframe(
        details,
        hide_index=True,
        width="stretch",
    )

    st.caption(
        "The original GTD summary field exists in "
        "the source CSV but was not retained in "
        "the cleansed dataset or loaded graph. "
        "This feature provides historical reference "
        "metadata and information availability."
    )


# ==========================================
# EXECUTIVE OVERVIEW
# ==========================================

def render_overview(filters):
    """Render the enhanced executive dashboard."""

    page_header(
        "Executive Overview",
        "Explore historical incident trends, geographical "
        "coverage, primary categories, and data quality."
    )

    overview = get_overview(**filters).iloc[0]

    total = int(overview["total_incidents"])

    st.sidebar.success("Database query successful")

    # Existing KPI cards.
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Incidents",
        f"{total:,}"
    )

    col2.metric(
        "Countries / Territories",
        f"{int(overview['total_countries']):,}"
    )

    col3.metric(
        "Geographical Regions",
        f"{int(overview['total_regions']):,}"
    )

    col4.metric(
        "Years Represented",
        f"{int(overview['years_represented']):,}"
    )

    if total == 0:

        st.info(
            "No records match the selected filters."
        )

        return

    st.divider()

    # ==========================================
    # EXISTING HISTORICAL TRENDS
    # ==========================================

    section_header(
        "Historical Trends",
        "Understand changes in recorded incident frequency."
    )

    yearly = get_yearly_trends(**filters)

    selected_years = range(
        filters["start_year"],
        filters["end_year"] + 1,
    )

    yearly = (
        yearly.set_index("year")
        .reindex(
            selected_years,
            fill_value=0,
        )
        .rename_axis("year")
        .reset_index()
    )

    yearly["incidents"] = (
        yearly["incidents"].astype(float)
    )

    yearly.loc[
        yearly["year"] == 1993,
        "incidents"
    ] = float("nan")

    trend_figure = line_chart(
        yearly,
        x="year",
        y="incidents",
        title="Annual Recorded Incidents",
        x_label="Year",
        y_label="Incident Count",
    )

    peak_year = int(
        yearly.loc[yearly["incidents"].idxmax(), "year"]
    ) if yearly["incidents"].notna().any() else None

    st.plotly_chart(
        trend_figure,
        width="stretch",
        alt=(
            f"Annual recorded incidents, {filters['start_year']}"
            f"-{filters['end_year']}, highest in {peak_year}"
            if peak_year is not None
            else "Annual recorded incidents; no records in the selected scope"
        ),
    )

    if filters["start_year"] <= 1993 <= filters["end_year"]:

        st.caption(
            "1993 is excluded from historical comparisons "
            "because source records are unavailable."
        )

    # ==========================================
    # EXISTING GEOGRAPHICAL DISTRIBUTION
    # ==========================================

    left, right = st.columns(2)

    with left:

        section_header(
            "Geographical Distribution"
        )

        regional = get_regional_summary(
            **filters
        )

        regional = regional.sort_values(
            "incidents"
        )

        region_figure = bar_chart(
            regional,
            x="incidents",
            y="region",
            title="Recorded Incidents by Region",
            x_label="Incident Count",
            y_label="Region",
            horizontal=True,
        )

        top_region = (
            regional.iloc[-1]["region"]
            if not regional.empty else None
        )

        st.plotly_chart(
            region_figure,
            width="stretch",
            alt=(
                f"Recorded incidents by region, highest in {top_region}"
                if top_region is not None
                else "Recorded incidents by region; no records in the selected scope"
            ),
        )

    # ==========================================
    # EXISTING DATA COVERAGE
    # ==========================================

    with right:

        section_header("Data Coverage")

        quality = get_data_quality(
            **filters
        ).iloc[0]

        fields = {
            "Complete Dates": "complete_dates",
            "Valid Coordinates": "valid_coordinates",
            "Known Cities": "known_cities",
            "Known Attribution": "known_attribution",
            "Known Fatalities": "known_fatalities",
            "Known Injuries": "known_injuries",
        }

        completeness = pd.DataFrame([
            {
                "field": label,
                "completeness": (
                    quality[column] / total * 100
                ),
            }
            for label, column in fields.items()
        ])

        quality_figure = completeness_chart(
            completeness,
            title="Information Completeness",
        )

        lowest_field = completeness.loc[
            completeness["completeness"].idxmin(), "field"
        ]

        st.plotly_chart(
            quality_figure,
            width="stretch",
            alt=f"Information completeness by field, lowest coverage in {lowest_field}",
        )

    # ==========================================
    # NEW PRIMARY WEAPON CATEGORY DISTRIBUTION
    # ==========================================

    st.divider()

    weapon_data = render_weapon_distribution(
        filters,
        total,
    )

    # ==========================================
    # NEW DYNAMIC KEY FINDINGS
    # ==========================================

    st.divider()

    render_overview_findings(
        yearly,
        weapon_data,
        quality,
        total,
    )

    # ==========================================
    # NEW INCIDENT RECORD REFERENCE
    # ==========================================

    st.divider()

    render_incident_reference(filters)

    # ==========================================
    # EXISTING AND ADDITIONAL CSV EXPORTS
    # ==========================================

    with st.expander(
        "Additional Data Exports (CSV)",
        expanded=False,
    ):

        st.caption(
            "Download aggregated numerical results "
            "for further analysis."
        )

        export1, export2, export3 = st.columns(3)

        with export1:

            st.download_button(
                "Download Annual Trends",
                data=yearly[
                    ["year", "incidents"]
                ].to_csv(index=False),
                file_name="gtd_annual_trends.csv",
                mime="text/csv",
            )

        with export2:

            st.download_button(
                "Download Regional Summary",
                data=regional.to_csv(index=False),
                file_name="gtd_regional_summary.csv",
                mime="text/csv",
            )

        with export3:

            if not weapon_data.empty:

                st.download_button(
                    "Download Category Summary",
                    data=weapon_data.to_csv(index=False),
                    file_name="gtd_primary_categories.csv",
                    mime="text/csv",
                )


# ==========================================
# PAGE ROUTING
# ==========================================

PAGE_RENDERERS = {
    "Executive Overview": render_overview,
    "Temporal Trends": render_temporal,
    "Geographic Analysis": render_geographic,
    "Group Attribution": render_attribution,
    "Casualty Analysis": render_casualties,
    "Data Governance": render_governance,
    "Incident Search": render_incident_search,
}

try:

    PAGE_RENDERERS[page](filters)

    # Retain existing report export functionality.
    if page != "Incident Search":
        render_exports(page, filters)

except Exception as error:

    st.error(
        "Unable to retrieve analytical results. "
        f"Error type: {type(error).__name__}"
    )


# ==========================================
# FOOTER
# ==========================================

dashboard_footer()
