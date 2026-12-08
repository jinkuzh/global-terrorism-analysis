"""
GTD Analytics - Main Dashboard Application

Integrates Neo4j connectivity, analytical queries,
interactive filters, navigation, visualization,
and analytical report exports.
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

from dashboard.queries import (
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

    filters = render_filters()

except Exception as error:

    st.error(
        "Unable to retrieve dashboard filters. "
        "Ensure Neo4j is running and .env is configured. "
        f"Error type: {type(error).__name__}"
    )

    st.stop()


# ==========================================
# EXECUTIVE OVERVIEW
# ==========================================

def render_overview(filters):
    """Render the executive-level analytical dashboard."""

    page_header(
        "Executive Overview",
        "Explore historical incident trends, geographical "
        "coverage, and dataset completeness."
    )

    overview = get_overview(**filters).iloc[0]

    total = int(overview["total_incidents"])

    st.sidebar.success("Database query successful")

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
    # HISTORICAL TRENDS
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
    # GEOGRAPHICAL DISTRIBUTION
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
    # DATA COVERAGE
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
    # OPTIONAL CSV EXPORTS
    # ==========================================

    with st.expander(
        "Additional Data Exports (CSV)",
        expanded=False,
    ):

        st.caption(
            "Download aggregated numerical results "
            "for further analysis."
        )

        export1, export2 = st.columns(2)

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
}

try:

    PAGE_RENDERERS[page](filters)

    # Shared report export interface for all six pages.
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
