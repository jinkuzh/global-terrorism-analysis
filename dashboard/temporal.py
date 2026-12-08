"""
GTD Analytics - Temporal Trends

Annual analysis uses OCCURRED_IN_YEAR.
Monthly analysis uses OCCURRED_ON.

Based on Jinkun's revised database design.
All queries are read-only.
"""

import calendar

import pandas as pd
import streamlit as st

from .queries import (
    get_yearly_trends,
    get_monthly_trends,
    get_regional_trends,
)

from .styles import (
    page_header,
    section_header,
)

from .visualizations import (
    line_chart,
    bar_chart,
)


# ==========================================
# DATA PREPARATION
# ==========================================

def annual_series(data, start, end):
    """Prepare annual data while preserving missing coverage."""

    result = (
        data.set_index("year")
        .reindex(range(start, end + 1))
    )

    result.index.name = "year"

    result["incidents"] = (
        result["incidents"]
        .fillna(0)
        .astype(float)
    )

    # The original dataset does not contain 1993 records.
    result.loc[
        result.index == 1993, "incidents"
    ] = float("nan")

    result = result.reset_index()

    # Calculate year-over-year percentage changes.
    previous = result["incidents"].shift()

    result["year_over_year_pct"] = (
        (result["incidents"] - previous)
        / previous.where(previous > 0)
        * 100
    )

    return result


def monthly_series(data, year):
    """Prepare monthly data for a selected covered year."""

    result = (
        data.set_index("month")
        .reindex(range(1, 13))
    )

    result.index.name = "month"

    result["incidents"] = (
        result["incidents"]
        .fillna(0)
        .astype(int)
    )

    result["year"] = year

    result = result.reset_index()

    result["month_name"] = result["month"].map(
        lambda m: calendar.month_abbr[m]
    )

    return result


# ==========================================
# TEMPORAL TRENDS PAGE
# ==========================================

def render_temporal(filters):
    """Render the temporal analysis dashboard."""

    page_header(
        "Temporal Trends",
        "Explore historical changes in recorded incident "
        "frequency using the Year and Date dimensions."
    )

    start = filters["start_year"]
    end = filters["end_year"]

    raw = get_yearly_trends(**filters)

    st.sidebar.success("Database query successful")

    # Handle empty analytical results.
    if raw.empty:
        st.info(
            "No records match the selected analytical scope."
        )

        if start <= 1993 <= end:
            st.caption(
                "1993 is not covered by the source dataset."
            )

        return

    annual = annual_series(raw, start, end)

    total = int(raw["incidents"].sum())

    covered = (
        end - start + 1
        - int(start <= 1993 <= end)
    )

    # ==========================================
    # KPI SUMMARY
    # ==========================================

    k1, k2, k3 = st.columns(3)

    k1.metric(
        "Recorded Incidents",
        f"{total:,}"
    )

    k2.metric(
        "Years with Records",
        f"{len(raw):,}"
    )

    k3.metric(
        "Mean per Covered Year",
        f"{total / covered:,.1f}" if covered else "N/A"
    )

    st.caption(
        "The mean includes zero-count years in the selected "
        "geography, but excludes the missing source year 1993."
    )

    st.divider()

    annual_tab, monthly_tab, regional_tab = st.tabs([
        "Annual Trends",
        "Monthly Analysis",
        "Regional Comparison",
    ])

    # ==========================================
    # ANNUAL TRENDS
    # ==========================================

    with annual_tab:

        section_header(
            "Annual Historical Trends",
            "Compare recorded counts and consecutive-year changes."
        )

        annual_figure = line_chart(
            annual,
            x="year",
            y="incidents",
            title="Recorded Incidents by Year",
            x_label="Year",
            y_label="Incident Count",
        )

        st.plotly_chart(
            annual_figure,
            width="stretch",
            key="temporal_annual_line",
            alt=f"Recorded incidents by year, {start}-{end}",
        )

        annual_bar = bar_chart(
            annual,
            x="year",
            y="incidents",
            title="Annual Count Comparison",
            x_label="Year",
            y_label="Incident Count",
        )

        st.plotly_chart(
            annual_bar,
            width="stretch",
            key="temporal_annual_bar",
            alt=f"Annual incident count comparison, {start}-{end}",
        )

        # Year-over-year percentage comparison.
        yoy = annual.dropna(
            subset=["year_over_year_pct"]
        )

        yoy_figure = bar_chart(
            yoy,
            x="year",
            y="year_over_year_pct",
            title="Year-over-Year Change",
            x_label="Year",
            y_label="Change (%)",
        )

        yoy_alt = "Year-over-year change in recorded incidents"

        if not yoy.empty:

            largest = yoy.loc[
                yoy["year_over_year_pct"].abs().idxmax()
            ]

            yoy_alt = (
                "Year-over-year change in recorded incidents, "
                f"largest swing in {int(largest['year'])} "
                f"({largest['year_over_year_pct']:+.0f}%)"
            )

        st.plotly_chart(
            yoy_figure,
            width="stretch",
            key="temporal_yoy",
            alt=yoy_alt,
        )

        st.caption(
            "Year-over-year change is shown only when "
            "the preceding year is covered and has "
            "a positive count. Missing coverage is never "
            "treated as zero."
        )

        if start <= 1993 <= end:
            st.warning(
                "1993: Source records are unavailable. "
                "The chart intentionally leaves a gap."
            )

        st.download_button(
            "Download Annual Comparison",
            data=annual[
                [
                    "year",
                    "incidents",
                    "year_over_year_pct",
                ]
            ].to_csv(index=False),
            file_name="gtd_temporal_annual.csv",
            mime="text/csv",
            key="temporal_export_annual",
        )

    # ==========================================
    # MONTHLY ANALYSIS
    # ==========================================

    with monthly_tab:

        section_header(
            "Monthly Historical Analysis",
            "Choose a covered year within the global filter range."
        )

        years = [
            y for y in range(start, end + 1)
            if y != 1993
        ]

        if not years:
            st.info(
                "No source-covered year is selected."
            )

        else:

            chosen = st.selectbox(
                "Analysis Year",
                years,
                index=len(years) - 1,
                key="temporal_month_year",
            )

            scope = {
                **filters,
                "start_year": chosen,
                "end_year": chosen,
            }

            months = monthly_series(
                get_monthly_trends(**scope),
                chosen,
            )

            annual_count = int(
                raw.loc[
                    raw["year"] == chosen,
                    "incidents"
                ].sum()
            )

            complete = int(
                months["incidents"].sum()
            )

            m1, m2, m3 = st.columns(3)

            m1.metric(
                "Annual Records",
                f"{annual_count:,}"
            )

            m2.metric(
                "Complete Dates",
                f"{complete:,}"
            )

            m3.metric(
                "Excluded Incomplete Dates",
                f"{annual_count - complete:,}"
            )

            if complete:

                monthly_figure = line_chart(
                    months,
                    x="month_name",
                    y="incidents",
                    title=(
                        f"Monthly Recorded Incidents - {chosen}"
                    ),
                    x_label="Month",
                    y_label="Incident Count",
                )

                peak_month = months.loc[
                    months["incidents"].idxmax(), "month_name"
                ]

                st.plotly_chart(
                    monthly_figure,
                    width="stretch",
                    key="temporal_month_line",
                    alt=(
                        f"Monthly recorded incidents for {chosen}, "
                        f"highest in {peak_month}"
                    ),
                )

            else:
                st.info(
                    "No complete-date records are "
                    "available for this selection."
                )

            st.caption(
                "Monthly counts use Date nodes only, "
                "in accordance with the database design. "
                "Zero indicates no complete-date records "
                "for that month, not necessarily no incidents."
            )

            st.download_button(
                "Download Monthly Summary",
                data=months.to_csv(index=False),
                file_name="gtd_temporal_monthly.csv",
                mime="text/csv",
                key="temporal_export_monthly",
            )

    # ==========================================
    # REGIONAL COMPARISON
    # ==========================================

    with regional_tab:

        section_header(
            "Regional Historical Trends",
            "Compare broad geographical distributions "
            "over the selected period."
        )

        regions = get_regional_trends(**filters)

        if regions.empty:
            st.info(
                "No regional records match the selected filters."
            )

        else:

            names = sorted(
                regions["region"].unique().tolist()
            )

            selected = st.multiselect(
                "Regions to Display",
                names,
                default=names,
                key="temporal_regions",
            )

            if selected:

                pieces = []

                for region in selected:

                    part = annual_series(
                        regions.loc[
                            regions["region"] == region,
                            ["year", "incidents"]
                        ],
                        start,
                        end,
                    )

                    part["region"] = region

                    pieces.append(part)

                comparison = pd.concat(
                    pieces,
                    ignore_index=True,
                )

                regional_figure = line_chart(
                    comparison,
                    x="year",
                    y="incidents",
                    title="Regional Historical Trends",
                    x_label="Year",
                    y_label="Incident Count",
                    color="region",
                )

                st.plotly_chart(
                    regional_figure,
                    width="stretch",
                    key="temporal_regional_line",
                    alt=(
                        "Regional historical incident trends for "
                        f"{', '.join(selected)}"
                    ),
                )

                st.download_button(
                    "Download Regional Trends",
                    data=comparison[
                        ["year", "region", "incidents"]
                    ].to_csv(index=False),
                    file_name="gtd_temporal_regional.csv",
                    mime="text/csv",
                    key="temporal_export_regions",
                )

            else:
                st.info(
                    "Select at least one region to display."
                )

        st.caption(
            "Historical recorded frequency is not "
            "a prediction of present-day risk."
        )
