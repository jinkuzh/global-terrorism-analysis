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
    filtered_query,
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


def get_named_group_directory(filters):
    """Return counts by primary source attribution label in the selected scope."""
    data = filtered_query(
        """
        MATCH (g:Group)-[:CARRIED_OUT]->(i)
        RETURN g.name AS group_name,
               count(DISTINCT i) AS attributed_records
        ORDER BY group_name
        """,
        **filters,
    )
    return data.sort_values(
        "group_name", key=lambda values: values.str.casefold()
    ).reset_index(drop=True)


def calculate_group_shares(data, total, identified):
    """Use the entire applied analytical scope as the denominator."""
    result = data.copy()
    result["share_named_pct"] = (
        result["attributed_records"] / identified * 100
        if identified else float("nan")
    )
    result["share_all_pct"] = (
        result["attributed_records"] / total * 100
        if total else float("nan")
    )
    return result


def render_named_group_reference(filters, total, identified):
    """Display an alphabetical directory and aggregate attribution insights."""
    section_header(
        "Known Group Directory",
        "Browse recorded primary attribution labels and their shares "
        "within the selected analytical scope."
    )

    if not identified:
        st.metric("Distinct Recorded Attribution Labels", "0")
        st.info("No named attribution records match the selected filters.")
        return

    directory = get_named_group_directory(filters)
    if directory.empty:
        st.warning("No named labels were returned for the identified records.")
        return

    directory = calculate_group_shares(directory, total, identified)
    label_count = len(directory)
    represented = int(directory["attributed_records"].sum())
    if represented != identified:
        st.warning(
            "Group counts do not reconcile with the identified record count. "
            "Review primary attribution relationship integrity."
        )

    a, b, c = st.columns(3)
    a.metric("Distinct Recorded Attribution Labels", f"{label_count:,}")
    b.metric("Records With Named Attribution", f"{identified:,}")
    c.metric("Named Attribution Share", f"{identified / total:.2%}")

    search_text = st.text_input(
        "Search group names",
        placeholder="Enter part of a group name, or leave empty for all",
        key="attribution_directory_search",
    ).strip()

    matches = directory.loc[
        directory["group_name"].str.contains(
            search_text, case=False, regex=False, na=False
        )
    ] if search_text else directory

    st.caption(
        f"Showing {len(matches):,} of {label_count:,} distinct labels. "
        "The directory is initially ordered alphabetically. "
        f"Shares use {identified:,} named records and {total:,} total records "
        "in the analytical scope, not the directory text search."
    )

    if matches.empty:
        st.info("No group names match the directory search.")
    else:
        display = matches.rename(columns={
            "group_name": "Recorded Group Name",
            "attributed_records": "Attributed Records",
            "share_named_pct": "Share of Named Records (%)",
            "share_all_pct": "Share of All Records (%)",
        })
        st.dataframe(
            display,
            hide_index=True,
            width="stretch",
            height=460,
            column_config={
                "Attributed Records": st.column_config.NumberColumn(format="%d"),
                "Share of Named Records (%)": st.column_config.NumberColumn(format="%.2f%%"),
                "Share of All Records (%)": st.column_config.NumberColumn(format="%.2f%%"),
            },
        )
        st.download_button(
            "Download Group Directory (CSV)",
            data=display.to_csv(index=False),
            file_name="gtd_named_group_directory.csv",
            mime="text/csv",
            key="attribution_directory_export",
        )

    section_header("Attribution Diversity and Coverage")
    median_count = directory["attributed_records"].median()
    single_count = int(directory["attributed_records"].eq(1).sum())
    missing = total - identified
    left, middle, right = st.columns(3)
    left.metric("Median Records per Label", f"{median_count:,.1f}")
    middle.metric("Labels with One Record", f"{single_count:,}")
    right.metric("Unknown Attribution Share", f"{missing / total:.2%}")
    st.markdown(
        f"- **Attribution diversity:** {single_count / label_count:.2%} of "
        "recorded labels are associated with only one record in this scope. "
        "The median describes a typical label's representation in the dataset.\n"
        f"- **Coverage limitation:** {missing:,} records ({missing / total:.2%}) "
        "have no named attribution and are excluded from the named-record shares."
    )
    st.caption(
        "Primary GTD attribution labels may include organizations, informal groups "
        "or other source labels. They do not measure the number of individual "
        "attackers, independently establish responsibility, or measure current activity."
    )

    # Preserve the existing single-label lookup functionality.
    names = matches["group_name"].tolist()
    key = "attribution_reference_name"
    if st.session_state.get(key) not in names:
        st.session_state[key] = None
    selected = st.selectbox(
        "Inspect a recorded attribution label (optional)",
        names,
        index=None,
        placeholder="Select a group name",
        key=key,
        disabled=not names,
    )
    if selected is not None:
        row = directory.loc[directory["group_name"].eq(selected)].iloc[0]
        a, b, c = st.columns(3)
        a.metric("Attributed Records", f"{int(row['attributed_records']):,}")
        b.metric("Share of Named Records", f"{row['share_named_pct']:.2f}%")
        c.metric("Share of All Records", f"{row['share_all_pct']:.2f}%")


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

        render_named_group_reference(filters, total, identified)

        st.divider()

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
