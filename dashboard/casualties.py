"""
GTD Analytics - Casualty Analysis

Provides aggregated historical human impact analysis
and casualty reporting completeness.

Reference: docs/database_design.md
"""

import pandas as pd
import streamlit as st
import plotly.express as px

from .queries import (
    get_casualty_summary,
    get_impact_by_year,
    get_regional_summary,
)

from .styles import (
    COLORS,
    page_header,
    section_header,
)

from .visualizations import (
    apply_chart_theme,
    line_chart,
    completeness_chart,
)


# ==========================================
# DISPLAY FORMATTING
# ==========================================

def format_count(value):
    """Format reported counts without replacing missing values."""

    if pd.isna(value):
        return "N/A"

    return f"{float(value):,.2f}".rstrip("0").rstrip(".")


def format_average(value):
    """Format average values."""

    if pd.isna(value):
        return "N/A"

    return f"{value:,.2f}"


# ==========================================
# CASUALTY ANALYSIS PAGE
# ==========================================

def render_casualties(filters):
    """Render historical human impact analysis."""

    page_header(
        "Casualty Analysis",
        "Explore reported historical human impact, "
        "regional differences, and reporting completeness."
    )

    summary = get_casualty_summary(**filters).iloc[0]

    total = int(summary["total_incidents"])

    st.sidebar.success("Database query successful")

    if total == 0:

        st.info(
            "No records match the selected analytical scope."
        )
        return

    fatalities = summary["reported_fatalities"]
    injuries = summary["reported_injuries"]

    known_fatalities = int(
        summary["known_fatality_records"]
    )

    known_injuries = int(
        summary["known_injury_records"]
    )

    # ==========================================
    # EXECUTIVE KPI CARDS
    # ==========================================

    k1, k2, k3, k4 = st.columns(4)

    k1.metric(
        "Reported Fatalities",
        format_count(fatalities)
    )

    k2.metric(
        "Reported Injuries",
        format_count(injuries)
    )

    k3.metric(
        "Average Fatalities",
        format_average(
            summary["average_known_fatalities"]
        )
    )

    k4.metric(
        "Average Injuries",
        format_average(
            summary["average_known_injuries"]
        )
    )

    st.caption(
        "Averages are calculated using records with "
        "known values for the respective measurement. "
        "Unknown values are not treated as zero."
    )

    st.divider()

    trend_tab, comparison_tab, quality_tab = st.tabs([
        "Historical Impact",
        "Regional Comparison",
        "Reporting Quality",
    ])

    # ==========================================
    # HISTORICAL IMPACT
    # ==========================================

    with trend_tab:

        section_header(
            "Historical Human Impact",
            "Compare annual reported fatalities "
            "and injuries over the selected period."
        )

        yearly = get_impact_by_year(**filters)

        annual = (
            yearly.set_index("year")
            .reindex(
                range(
                    filters["start_year"],
                    filters["end_year"] + 1,
                )
            )
            .rename_axis("year")
            .reset_index()
        )

        # Preserve unavailable historical information.
        annual.loc[
            annual["year"] == 1993,
            ["fatalities", "wounded"]
        ] = float("nan")

        annual_long = annual.melt(
            id_vars=["year"],
            value_vars=[
                "fatalities",
                "wounded",
            ],
            var_name="measurement",
            value_name="reported_count",
        )

        annual_long["measurement"] = (
            annual_long["measurement"].replace({
                "fatalities": "Reported Fatalities",
                "wounded": "Reported Injuries",
            })
        )

        trend_figure = line_chart(
            annual_long,
            x="year",
            y="reported_count",
            color="measurement",
            title="Reported Human Impact Over Time",
            x_label="Year",
            y_label="Reported Count",
        )

        st.plotly_chart(
            trend_figure,
            width="stretch",
            key="casualty_historical_trends",
            alt="Reported fatalities and injuries over time",
        )

        st.caption(
            "Missing measurements remain unavailable. "
            "The source dataset does not cover 1993."
        )

        # ==========================================
        # AGGREGATED SCATTER ANALYSIS
        # ==========================================

        section_header(
            "Fatalities and Injuries Relationship",
            "Each point represents an aggregated "
            "historical year."
        )

        scatter_data = yearly.dropna(
            subset=[
                "fatalities",
                "wounded",
            ]
        )

        if scatter_data.empty:

            st.info(
                "Insufficient reported information "
                "for the selected scope."
            )

        else:

            scatter_figure = px.scatter(
                scatter_data,
                x="fatalities",
                y="wounded",
                hover_name="year",
                title=(
                    "Annual Reported Fatalities "
                    "vs. Injuries"
                ),
                labels={
                    "fatalities": "Reported Fatalities",
                    "wounded": "Reported Injuries",
                    "year": "Year",
                },
                color_discrete_sequence=[
                    COLORS["primary"]
                ],
            )

            scatter_figure.update_traces(
                marker=dict(
                    size=11,
                    opacity=0.8,
                    line=dict(
                        width=1,
                        color=COLORS["border"],
                    ),
                )
            )

            st.plotly_chart(
                apply_chart_theme(
                    scatter_figure,
                    height=450,
                ),
                width="stretch",
                key="casualty_annual_scatter",
                alt="Annual reported fatalities versus injuries, one point per year",
            )

            st.caption(
                "This visualization compares annual "
                "aggregate measurements, not individual "
                "incidents. It does not establish causation."
            )

        # ==========================================
        # HISTORICAL RESULTS EXPORT
        # ==========================================

        section_header("Annual Summary Table")

        st.dataframe(
            annual.rename(columns={
                "year": "Year",
                "incidents": "Recorded Incidents",
                "fatalities": "Reported Fatalities",
                "wounded": "Reported Injuries",
                "known_fatality_records":
                    "Known Fatality Records",
                "known_injury_records":
                    "Known Injury Records",
            }),
            hide_index=True,
            width="stretch",
            alt="Annual reported fatalities and injuries with reporting coverage",
        )

        st.download_button(
            "Download Historical Impact",
            data=annual.to_csv(index=False),
            file_name="gtd_historical_impact.csv",
            mime="text/csv",
            key="casualty_export_annual",
        )

    # ==========================================
    # REGIONAL COMPARISON
    # ==========================================

    with comparison_tab:

        section_header(
            "Regional Human Impact",
            "Compare reported historical measurements "
            "across geographical regions."
        )

        regional = get_regional_summary(**filters)

        regional = regional.sort_values("region")

        regional_long = regional.melt(
            id_vars=["region"],
            value_vars=[
                "fatalities",
                "wounded",
            ],
            var_name="measurement",
            value_name="reported_count",
        )

        regional_long["measurement"] = (
            regional_long["measurement"].replace({
                "fatalities": "Reported Fatalities",
                "wounded": "Reported Injuries",
            })
        )

        if regional_long["reported_count"].notna().any():

            figure = px.bar(
                regional_long,
                x="reported_count",
                y="region",
                color="measurement",
                orientation="h",
                barmode="group",
                title="Reported Human Impact by Region",
                labels={
                    "reported_count": "Reported Count",
                    "region": "Region",
                    "measurement": "Measurement",
                },
                color_discrete_map={
                    "Reported Fatalities":
                        COLORS["primary"],
                    "Reported Injuries":
                        "#2DD4BF",
                },
            )

            figure = apply_chart_theme(
                figure,
                height=550,
            )

            st.plotly_chart(
                figure,
                width="stretch",
                key="casualty_regional_comparison",
                alt="Reported fatalities and injuries by region",
            )

        else:

            st.info(
                "No reported casualty measurements "
                "are available for this selection."
            )

        st.caption(
            "Reported totals exclude missing values. "
            "Differences in reporting completeness and "
            "historical coverage should be considered "
            "when comparing geographical areas."
        )

        # Calculate coverage percentages.
        regional["fatality_coverage_pct"] = (
            regional["known_fatality_records"]
            / regional["incidents"] * 100
        ).round(2)

        regional["injury_coverage_pct"] = (
            regional["known_injury_records"]
            / regional["incidents"] * 100
        ).round(2)

        section_header("Regional Impact Summary")

        st.dataframe(
            regional.rename(columns={
                "region": "Region",
                "incidents": "Recorded Incidents",
                "fatalities": "Reported Fatalities",
                "wounded": "Reported Injuries",
                "known_fatality_records":
                    "Known Fatality Records",
                "known_injury_records":
                    "Known Injury Records",
                "fatality_coverage_pct":
                    "Fatality Coverage (%)",
                "injury_coverage_pct":
                    "Injury Coverage (%)",
            }),
            hide_index=True,
            width="stretch",
            alt="Regional human impact summary with reporting coverage",
        )

        st.download_button(
            "Download Regional Impact Summary",
            data=regional.to_csv(index=False),
            file_name="gtd_regional_impact.csv",
            mime="text/csv",
            key="casualty_export_regional",
        )

    # ==========================================
    # CASUALTY REPORTING QUALITY
    # ==========================================

    with quality_tab:

        section_header(
            "Casualty Reporting Completeness",
            "Evaluate whether sufficient information "
            "is available to interpret the reported results."
        )

        fatality_coverage = (
            known_fatalities / total * 100
        )

        injury_coverage = (
            known_injuries / total * 100
        )

        q1, q2 = st.columns(2)

        q1.metric(
            "Fatality Reporting Coverage",
            f"{fatality_coverage:.2f}%"
        )

        q2.metric(
            "Injury Reporting Coverage",
            f"{injury_coverage:.2f}%"
        )

        quality = pd.DataFrame([
            {
                "field": "Fatality Information",
                "completeness": fatality_coverage,
            },
            {
                "field": "Injury Information",
                "completeness": injury_coverage,
            },
        ])

        quality_figure = completeness_chart(
            quality,
            title="Casualty Information Completeness",
        )

        st.plotly_chart(
            quality_figure,
            width="stretch",
            key="casualty_quality_chart",
            alt=(
                "Casualty information completeness, fatality "
                f"{fatality_coverage:.0f}% vs. injury "
                f"{injury_coverage:.0f}%"
            ),
        )

        coverage_table = pd.DataFrame([
            {
                "measurement": "Fatalities",
                "total_records": total,
                "known_values": known_fatalities,
                "missing_values":
                    total - known_fatalities,
                "coverage_pct":
                    round(fatality_coverage, 2),
            },
            {
                "measurement": "Injuries",
                "total_records": total,
                "known_values": known_injuries,
                "missing_values":
                    total - known_injuries,
                "coverage_pct":
                    round(injury_coverage, 2),
            },
        ])

        st.dataframe(
            coverage_table.rename(columns={
                "measurement": "Measurement",
                "total_records": "Total Records",
                "known_values": "Known Values",
                "missing_values": "Missing Values",
                "coverage_pct": "Coverage (%)",
            }),
            hide_index=True,
            width="stretch",
            alt="Casualty reporting coverage, known versus missing values",
        )

        st.download_button(
            "Download Reporting Quality Summary",
            data=coverage_table.to_csv(index=False),
            file_name="gtd_casualty_quality.csv",
            mime="text/csv",
            key="casualty_export_quality",
        )

    # ==========================================
    # INTERPRETATION AND LIMITATIONS
    # ==========================================

    st.divider()

    section_header("Interpretation and Limitations")

    st.markdown(
        """
        - Reported fatalities and injuries are based on
          the values recorded in the original dataset.
        - Zero casualties and unknown casualty values
          are treated differently.
        - Average values use records with known
          measurements as their denominator.
        - Reported fatalities may include perpetrators.
        - Historical reported totals are not necessarily
          complete estimates of actual human impact.
        """
    )
