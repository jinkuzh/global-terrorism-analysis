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
    get_country_summary,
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
# DYNAMIC ANNUAL FINDINGS
# ==========================================

def annual_changes(annual):
    """Calculate count changes between consecutive covered years."""

    result = annual[["year", "incidents", "year_over_year_pct"]].copy()
    result = result.sort_values("year").reset_index(drop=True)
    result["previous"] = result["incidents"].shift()
    result["change"] = result["incidents"] - result["previous"]

    consecutive = result["year"].diff().eq(1)
    return result.loc[consecutive].dropna(subset=["change"])


def country_changes(filters, before, after):
    """Reconcile country-level count changes with the net annual change."""

    def counts(year, column):
        data = get_country_summary(**{
            **filters, "start_year": year, "end_year": year,
        })
        return data[["country", "incidents"]].rename(
            columns={"incidents": column}
        )

    data = counts(before, "previous").merge(
        counts(after, "current"), on="country", how="outer"
    )
    data[["previous", "current"]] = (
        data[["previous", "current"]].fillna(0).astype(int)
    )
    data["change"] = data["current"] - data["previous"]
    return data


def render_annual_findings(annual, filters):
    """Explain aggregate historical changes within the current scope."""

    section_header(
        "Dynamic Key Findings",
        "Compare consecutive covered years and explore geographical contributions."
    )

    changes = annual_changes(annual)
    if changes.empty:
        st.info("Select at least two consecutive covered years to compare changes.")
        return

    increases = changes.loc[changes["change"] > 0]
    decreases = changes.loc[changes["change"] < 0]
    choices = {}

    left, right = st.columns(2)
    for column, title, subset, ascending in (
        (left, "Largest Annual Increase", increases, False),
        (right, "Largest Annual Decrease", decreases, True),
    ):
        with column:
            if subset.empty:
                st.metric(title, "N/A")
                st.caption("No change in this direction within the selected scope.")
                continue

            row = subset.sort_values(
                ["change", "year"], ascending=[ascending, True]
            ).iloc[0]
            year = int(row["year"])
            change = int(row["change"])
            st.metric(title, f"{change:+,} records")
            pct = row["year_over_year_pct"]
            suffix = (f" ({pct:+.1f}%)" if pd.notna(pct)
                      else " (percentage undefined: previous count was zero)")
            st.caption(f"{year - 1} to {year}{suffix}.")
            choices[title] = row

    st.caption(
        "Largest changes are measured by absolute record-count differences, "
        "not percentage change. Ties use the earliest comparison. "
        "No comparison bridges the missing source year 1993."
    )

    if filters.get("country") or not choices:
        return

    if not st.toggle(
        "Show country contributions", key="temporal_country_contributions"
    ):
        return

    choice = st.selectbox(
        "Annual Change to Explore", list(choices),
        key="temporal_contribution_choice",
    )
    row = choices[choice]
    after = int(row["year"])
    before = after - 1
    net = int(row["change"])
    data = country_changes(filters, before, after)

    if int(data["change"].sum()) != net:
        st.warning("Country changes do not reconcile with the annual total.")
        return

    positive = int(data.loc[data["change"] > 0, "change"].sum())
    negative = int(data.loc[data["change"] < 0, "change"].sum())
    a, b, c = st.columns(3)
    a.metric("Combined Increases", f"{positive:+,}")
    b.metric("Combined Decreases", f"{negative:+,}")
    c.metric("Net Annual Change", f"{net:+,}")

    # Show the largest same-direction contributors, with all changes downloadable.
    contributors = data.loc[data["change"] * net > 0].sort_values(
        ["change", "country"], ascending=[net < 0, True]
    ).head(5)
    columns = {
        "country": "Country / Territory",
        "previous": str(before),
        "current": str(after),
        "change": "Net Change",
    }
    st.dataframe(
        contributors.rename(columns=columns),
        hide_index=True, width="stretch",
    )
    st.caption(
        "Up to five countries with the largest changes in the same direction "
        "as the net annual change are shown. Changes elsewhere may offset these "
        "contributions. This describes historical recorded counts, not causes."
    )
    st.download_button(
        "Download Country Contributions",
        data=data.sort_values("country").rename(columns=columns).to_csv(index=False),
        file_name=f"gtd_temporal_country_changes_{before}_{after}.csv",
        mime="text/csv", key="temporal_export_contributions",
    )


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

        render_annual_findings(annual, filters)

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
