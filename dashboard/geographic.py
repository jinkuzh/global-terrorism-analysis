"""
GTD Analytics - Geographic Analysis

Based on the geographic analysis requirements in
docs/database_design.md.

Provides country-level and regional historical analysis
using the revised Neo4j graph schema.
"""

import pandas as pd
import streamlit as st

from .queries import (
    get_overview,
    get_country_summary,
    get_regional_summary,
    get_data_quality,
)

from .styles import (
    page_header,
    section_header,
)

from .visualizations import (
    bar_chart,
    country_map,
    completeness_chart,
)


def render_geographic(filters):
    """Render the geographic analysis dashboard."""

    page_header(
        "Geographic Analysis",
        "Explore historical geographical distributions, "
        "regional differences, and reporting coverage."
    )

    overview = get_overview(**filters).iloc[0]

    total = int(overview["total_incidents"])

    st.sidebar.success("Database query successful")

    if total == 0:
        st.info(
            "No records match the selected analytical scope."
        )
        return

    countries = get_country_summary(**filters)
    regions = get_regional_summary(**filters)
    quality = get_data_quality(**filters).iloc[0]

    # ==========================================
    # GEOGRAPHICAL KPI CARDS
    # ==========================================

    k1, k2, k3, k4 = st.columns(4)

    k1.metric(
        "Recorded Incidents",
        f"{total:,}"
    )

    k2.metric(
        "Countries / Territories",
        f"{int(overview['total_countries']):,}"
    )

    k3.metric(
        "Regions Represented",
        f"{int(overview['total_regions']):,}"
    )

    coordinate_coverage = (
        quality["valid_coordinates"] / total * 100
    )

    k4.metric(
        "Coordinate Coverage",
        f"{coordinate_coverage:.1f}%"
    )

    st.caption(
        "All statistics reflect the selected year range, "
        "region, and country filters."
    )

    st.divider()

    map_tab, country_tab, region_tab = st.tabs([
        "World Map",
        "Country Comparison",
        "Regional Comparison",
    ])

    # ==========================================
    # WORLD MAP
    # ==========================================

    with map_tab:

        section_header(
            "Global Geographic Distribution",
            "Explore aggregated historical records "
            "by country or territory."
        )

        show_map = st.toggle(
            "Display interactive world map",
            value=False,
            key="geo_show_map",
        )

        if show_map:

            map_figure = country_map(
                countries,
                location="country",
                value="incidents",
                title="Historical Incident Distribution",
            )

            top_country = countries.sort_values(
                "incidents", ascending=False
            ).iloc[0]["country"] if not countries.empty else None

            st.plotly_chart(
                map_figure,
                width="stretch",
                key="geo_world_map",
                alt=(
                    f"World map of recorded incidents by country, "
                    f"highest in {top_country}"
                    if top_country is not None
                    else "World map of recorded incidents by country"
                ),
            )

        else:

            st.info(
                "Enable the world map to display the "
                "interactive geographical visualization. "
                "All other analysis functions work "
                "without the map."
            )

        st.caption(
            "Historical country and territory names may "
            "not match modern geographical boundaries. "
            "Some records may therefore not appear on the map."
        )

        st.caption(
            "The map may require external geographic resources. "
            "Offline map functionality has not yet been verified."
        )

        st.dataframe(
            countries.rename(columns={
                "country": "Country / Territory",
                "region": "Region",
                "incidents": "Recorded Incidents",
            }),
            hide_index=True,
            width="stretch",
            alt="Recorded incidents per country or territory, with region",
        )

        st.download_button(
            "Download Geographic Summary",
            data=countries.to_csv(index=False),
            file_name="gtd_geographic_summary.csv",
            mime="text/csv",
            key="geo_map_export",
        )

    # ==========================================
    # COUNTRY COMPARISON
    # ==========================================

    with country_tab:

        section_header(
            "Country Comparison",
            "Compare historical recorded incident counts "
            "across countries and territories."
        )

        display_limit = st.selectbox(
            "Number of Countries to Display",
            [5, 10, 15, 20, 50],
            index=1,
            key="geo_country_limit",
        )

        country_display = (
            countries.sort_values(
                "incidents",
                ascending=False,
            )
            .head(display_limit)
            .sort_values("incidents")
        )

        country_figure = bar_chart(
            country_display,
            x="incidents",
            y="country",
            title="Recorded Incidents by Country",
            x_label="Incident Count",
            y_label="Country / Territory",
            horizontal=True,
        )

        country_figure.update_layout(
            height=max(
                400,
                len(country_display) * 27 + 120
            )
        )

        st.plotly_chart(
            country_figure,
            width="stretch",
            key="geo_country_bar",
            alt=(
                f"Top {len(country_display)} countries by recorded "
                f"incidents, highest in {country_display.iloc[-1]['country']}"
                if not country_display.empty
                else "Top countries by recorded incidents"
            ),
        )

        country_table = countries.copy()

        country_table["share_pct"] = (
            country_table["incidents"]
            / total * 100
        ).round(2)

        country_table = country_table.sort_values(
            "incidents",
            ascending=False,
        )

        section_header("Country Summary Table")

        st.dataframe(
            country_table.rename(columns={
                "country": "Country / Territory",
                "region": "Region",
                "incidents": "Recorded Incidents",
                "share_pct": "Share of Selected Records (%)",
            }),
            hide_index=True,
            width="stretch",
            alt="Country comparison table, ranked by recorded incidents",
        )

        st.download_button(
            "Download Country Comparison",
            data=country_table.to_csv(index=False),
            file_name="gtd_country_comparison.csv",
            mime="text/csv",
            key="geo_country_export",
        )

    # ==========================================
    # REGIONAL COMPARISON
    # ==========================================

    with region_tab:

        section_header(
            "Regional Comparison",
            "Compare historical frequency and reported "
            "human impact across geographical regions."
        )

        metric_options = {
            "Recorded Incidents": "incidents",
            "Reported Fatalities": "fatalities",
            "Reported Injuries": "wounded",
        }

        selected_metric = st.selectbox(
            "Comparison Metric",
            list(metric_options.keys()),
            key="geo_region_metric",
        )

        metric_column = metric_options[selected_metric]

        regional_display = (
            regions.dropna(subset=[metric_column])
            .sort_values(metric_column)
        )

        region_figure = bar_chart(
            regional_display,
            x=metric_column,
            y="region",
            title=f"{selected_metric} by Region",
            x_label=selected_metric,
            y_label="Region",
            horizontal=True,
        )

        st.plotly_chart(
            region_figure,
            width="stretch",
            key="geo_region_bar",
            alt=(
                f"{selected_metric} by region, highest in "
                f"{regional_display.iloc[-1]['region']}"
                if not regional_display.empty
                else f"{selected_metric} by region"
            ),
        )

        if selected_metric != "Recorded Incidents":

            st.caption(
                "Reported casualty totals exclude unknown "
                "values. They do not represent complete "
                "estimates of historical human impact."
            )

        regional_table = regions.copy()

        regional_table["fatality_coverage_pct"] = (
            regional_table["known_fatality_records"]
            / regional_table["incidents"] * 100
        ).round(2)

        regional_table["injury_coverage_pct"] = (
            regional_table["known_injury_records"]
            / regional_table["incidents"] * 100
        ).round(2)

        section_header("Regional Summary Table")

        st.dataframe(
            regional_table.rename(columns={
                "region": "Region",
                "incidents": "Recorded Incidents",
                "fatalities": "Reported Fatalities",
                "wounded": "Reported Injuries",
                "known_fatality_records": "Known Fatality Records",
                "known_injury_records": "Known Injury Records",
                "fatality_coverage_pct": "Fatality Coverage (%)",
                "injury_coverage_pct": "Injury Coverage (%)",
            }),
            hide_index=True,
            width="stretch",
            alt="Regional incident and casualty summary with reporting coverage",
        )

        st.download_button(
            "Download Regional Comparison",
            data=regional_table.to_csv(index=False),
            file_name="gtd_regional_comparison.csv",
            mime="text/csv",
            key="geo_region_export",
        )

    # ==========================================
    # GEOGRAPHICAL DATA QUALITY
    # ==========================================

    st.divider()

    section_header(
        "Geographical Data Quality",
        "Understand the completeness of location "
        "and casualty information."
    )

    fields = {
        "Valid Coordinates": "valid_coordinates",
        "Known Cities": "known_cities",
        "Known Fatalities": "known_fatalities",
        "Known Injuries": "known_injuries",
    }

    coverage = pd.DataFrame([
        {
            "field": label,
            "completeness": (
                quality[column] / total * 100
            ),
        }
        for label, column in fields.items()
    ])

    lowest_geo_field = coverage.loc[
        coverage["completeness"].idxmin(), "field"
    ]

    st.plotly_chart(
        completeness_chart(
            coverage,
            title="Geographic Reporting Completeness",
        ),
        width="stretch",
        key="geo_completeness",
        alt=f"Geographic reporting completeness, lowest in {lowest_geo_field}",
    )

    st.caption(
        "Historical incident frequency should not be "
        "interpreted as a prediction of current risk."
    )
