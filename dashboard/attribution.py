"""
GTD Analytics - Group Attribution Analysis

Analyzes recorded group attribution and reporting
completeness using the revised Neo4j graph schema.

Reference: docs/database_design.md
"""

import pandas as pd
import streamlit as st
import plotly.express as px

from .queries import (
    get_attribution_summary,
    get_attribution_by_year,
    get_attribution_by_region,
)

from .styles import (
    COLORS,
    page_header,
    section_header,
)

from .visualizations import (
    apply_chart_theme,
    line_chart,
    donut_chart,
)


def render_attribution(filters):
    """Render the group attribution analysis page."""

    page_header(
        "Group Attribution",
        "Explore historical group attribution, "
        "reporting completeness, and information reliability."
    )

    summary = get_attribution_summary(**filters).iloc[0]

    total = int(summary["total_incidents"])
    identified = int(summary["identified"])
    unidentified = int(summary["unidentified"])

    st.sidebar.success("Database query successful")

    if total == 0:
        st.info(
            "No records match the selected analytical scope."
        )
        return

    attribution_rate = identified / total * 100

    # ==========================================
    # KPI SUMMARY
    # ==========================================

    k1, k2, k3, k4 = st.columns(4)

    k1.metric(
        "Recorded Incidents",
        f"{total:,}"
    )

    k2.metric(
        "Identified Attribution",
        f"{identified:,}"
    )

    k3.metric(
        "Unknown Attribution",
        f"{unidentified:,}"
    )

    k4.metric(
        "Attribution Rate",
        f"{attribution_rate:.1f}%"
    )

    st.caption(
        "Identified attribution means that an incident "
        "has a CARRIED_OUT relationship to a named Group node."
    )

    st.divider()

    overview_tab, temporal_tab, region_tab = st.tabs([
        "Attribution Overview",
        "Historical Trends",
        "Regional Comparison",
    ])

    # ==========================================
    # ATTRIBUTION OVERVIEW
    # ==========================================

    with overview_tab:

        section_header(
            "Attribution Distribution",
            "Understand the proportion of records with "
            "identified and unidentified attribution."
        )

        distribution = pd.DataFrame({
            "status": [
                "Identified",
                "Unknown",
            ],
            "records": [
                identified,
                unidentified,
            ],
        })

        distribution["share_pct"] = (
            distribution["records"] / total * 100
        ).round(2)

        left, right = st.columns([3, 2])

        with left:

            figure = donut_chart(
                distribution,
                names="status",
                values="records",
                title="Recorded Attribution Coverage",
            )

            figure.update_traces(
                marker=dict(
                    colors=[
                        COLORS["primary"],
                        COLORS["secondary"],
                    ]
                )
            )

            st.plotly_chart(
                figure,
                width="stretch",
                key="attribution_distribution",
                alt=(
                    f"Attribution coverage, {attribution_rate:.0f}% "
                    "identified"
                ),
            )

        with right:

            section_header("Key Findings")

            st.markdown(
                f"**{attribution_rate:.1f}%** of records "
                "have named attribution."
            )

            st.markdown(
                f"**{100 - attribution_rate:.1f}%** "
                "have unidentified attribution."
            )

            st.info(
                "Unknown attribution represents missing "
                "or unidentified group information. "
                "It does not establish the absence of "
                "a perpetrator."
            )

        st.dataframe(
            distribution.rename(columns={
                "status": "Attribution Status",
                "records": "Incident Records",
                "share_pct": "Share (%)",
            }),
            hide_index=True,
            width="stretch",
            alt="Identified versus unknown attribution, record counts and share",
        )

        st.download_button(
            "Download Attribution Summary",
            data=distribution.to_csv(index=False),
            file_name="gtd_attribution_summary.csv",
            mime="text/csv",
            key="attribution_export_summary",
        )

    # ==========================================
    # HISTORICAL ATTRIBUTION TRENDS
    # ==========================================

    with temporal_tab:

        section_header(
            "Historical Attribution Trends",
            "Examine changes in attribution coverage "
            "over the selected historical period."
        )

        yearly = get_attribution_by_year(**filters)

        yearly = (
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

        count_columns = [
            "total_incidents",
            "identified",
            "unidentified",
        ]

        yearly[count_columns] = (
            yearly[count_columns].fillna(0)
        )

        yearly.loc[
            yearly["year"] == 1993,
            count_columns
        ] = float("nan")

        yearly["attribution_rate"] = (
            yearly["identified"]
            / yearly["total_incidents"].where(
                yearly["total_incidents"] > 0
            )
            * 100
        )

        trend_figure = line_chart(
            yearly,
            x="year",
            y="attribution_rate",
            title="Historical Attribution Rate",
            x_label="Year",
            y_label="Identified Attribution (%)",
        )

        trend_figure.update_yaxes(
            range=[0, 100],
            ticksuffix="%",
        )

        peak_rate_row = (
            yearly.dropna(subset=["attribution_rate"])
            .loc[yearly["attribution_rate"].idxmax()]
            if yearly["attribution_rate"].notna().any() else None
        )

        st.plotly_chart(
            trend_figure,
            width="stretch",
            key="attribution_yearly_rate",
            alt=(
                "Historical attribution rate, highest in "
                f"{int(peak_rate_row['year'])} "
                f"({peak_rate_row['attribution_rate']:.0f}%)"
                if peak_rate_row is not None
                else "Historical attribution rate"
            ),
        )

        yearly_long = yearly.melt(
            id_vars=["year"],
            value_vars=[
                "identified",
                "unidentified",
            ],
            var_name="status",
            value_name="records",
        )

        yearly_long["status"] = (
            yearly_long["status"].replace({
                "identified": "Identified",
                "unidentified": "Unknown",
            })
        )

        figure = px.bar(
            yearly_long,
            x="year",
            y="records",
            color="status",
            title="Annual Attribution Coverage",
            barmode="stack",
            labels={
                "year": "Year",
                "records": "Recorded Incidents",
                "status": "Attribution",
            },
            color_discrete_map={
                "Identified": COLORS["primary"],
                "Unknown": COLORS["secondary"],
            },
        )

        st.plotly_chart(
            apply_chart_theme(figure),
            width="stretch",
            key="attribution_yearly_counts",
            alt="Annual attribution coverage, identified versus unknown",
        )

        st.caption(
            "Attribution rates are undefined for years "
            "without matching incident records. "
            "Missing 1993 source coverage is preserved."
        )

        st.download_button(
            "Download Historical Attribution Trends",
            data=yearly.to_csv(index=False),
            file_name="gtd_attribution_yearly.csv",
            mime="text/csv",
            key="attribution_export_yearly",
        )

    # ==========================================
    # REGIONAL ATTRIBUTION COMPARISON
    # ==========================================

    with region_tab:

        section_header(
            "Regional Attribution Comparison",
            "Compare the completeness of recorded "
            "attribution information across regions."
        )

        regional = get_attribution_by_region(**filters)

        regional["identified_pct"] = (
            regional["identified"]
            / regional["total_incidents"] * 100
        )

        regional["unknown_pct"] = (
            regional["unidentified"]
            / regional["total_incidents"] * 100
        )

        metric = st.radio(
            "Comparison Format",
            [
                "Percentage",
                "Record Count",
            ],
            horizontal=True,
            key="attribution_region_format",
        )

        if metric == "Percentage":

            columns = [
                "identified_pct",
                "unknown_pct",
            ]

            axis_title = "Share of Records (%)"

        else:

            columns = [
                "identified",
                "unidentified",
            ]

            axis_title = "Recorded Incidents"

        regional_long = regional.melt(
            id_vars=["region"],
            value_vars=columns,
            var_name="status",
            value_name="value",
        )

        regional_long["status"] = (
            regional_long["status"].replace({
                "identified_pct": "Identified",
                "unknown_pct": "Unknown",
                "identified": "Identified",
                "unidentified": "Unknown",
            })
        )

        figure = px.bar(
            regional_long,
            x="value",
            y="region",
            color="status",
            orientation="h",
            barmode="stack",
            title="Regional Attribution Coverage",
            labels={
                "value": axis_title,
                "region": "Region",
                "status": "Attribution",
            },
            color_discrete_map={
                "Identified": COLORS["primary"],
                "Unknown": COLORS["secondary"],
            },
        )

        figure = apply_chart_theme(
            figure,
            height=500,
        )

        if metric == "Percentage":

            figure.update_xaxes(
                range=[0, 100],
                ticksuffix="%",
            )

        top_identified_region = regional.sort_values(
            "identified_pct", ascending=False
        ).iloc[0]["region"] if not regional.empty else None

        st.plotly_chart(
            figure,
            width="stretch",
            key="attribution_region_chart",
            alt=(
                f"Regional attribution coverage by {metric.lower()}, "
                f"highest identified share in {top_identified_region}"
                if top_identified_region is not None
                else f"Regional attribution coverage by {metric.lower()}"
            ),
        )

        section_header("Regional Attribution Summary")

        display = regional.copy()

        display["identified_pct"] = (
            display["identified_pct"].round(2)
        )

        display["unknown_pct"] = (
            display["unknown_pct"].round(2)
        )

        st.dataframe(
            display.rename(columns={
                "region": "Region",
                "total_incidents": "Total Records",
                "identified": "Identified",
                "unidentified": "Unknown",
                "identified_pct": "Identified (%)",
                "unknown_pct": "Unknown (%)",
            }),
            hide_index=True,
            width="stretch",
            alt="Regional attribution summary, identified and unknown shares",
        )

        st.download_button(
            "Download Regional Attribution Summary",
            data=display.to_csv(index=False),
            file_name="gtd_attribution_regional.csv",
            mime="text/csv",
            key="attribution_export_regional",
        )

    # ==========================================
    # INTERPRETATION NOTES
    # ==========================================

    st.divider()

    section_header("Interpretation and Limitations")

    st.markdown(
        """
        - Attribution represents the primary named group
          recorded in the source dataset.
        - Unidentified attribution remains separate from
          named attribution.
        - Recorded attribution is not independent
          confirmation of responsibility.
        - Differences in attribution rates may reflect
          reporting and data collection limitations.
        """
    )
