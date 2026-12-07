
"""
GTD Analytics - Analytical Report Exports

Generates PDF reports and high-resolution PNG charts
from filtered Neo4j analytical results.

Reports are generated only when requested by the user.
"""

from datetime import datetime
from io import BytesIO
from threading import Lock
from xml.sax.saxutils import escape

import pandas as pd
import streamlit as st

from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
)

from .queries import (
    get_overview,
    get_yearly_trends,
    get_regional_summary,
    get_attribution_summary,
    get_attribution_by_year,
    get_casualty_summary,
    get_impact_by_year,
    get_data_quality,
)


# ==========================================
# EXPORT CONFIGURATION
# ==========================================

NAVY = "#1E3A5F"
BLUE = "#2563EB"
TEAL = "#0D9488"
GRAY = "#64748B"
LIGHT = "#F1F5F9"

CHART_LOCK = Lock()


def format_value(value):
    """Format report values while preserving missing data."""

    if pd.isna(value):
        return "N/A"

    if isinstance(value, str):
        return value

    return f"{float(value):,.2f}".rstrip("0").rstrip(".")


def annual_data(data, filters, count_columns=()):
    """Preserve unavailable years in historical charts."""

    result = (
        data.set_index("year")
        .reindex(
            range(
                filters["start_year"],
                filters["end_year"] + 1,
            )
        )
        .rename_axis("year")
        .reset_index()
    )

    for column in count_columns:

        result[column] = result[column].fillna(0)

    result.loc[
        result["year"] == 1993,
        result.columns != "year",
    ] = float("nan")

    return result


# ==========================================
# PAGE-SPECIFIC REPORT CONTENT
# ==========================================

def get_report_content(page, filters):
    """Retrieve aggregated report content for the current page."""

    overview = get_overview(**filters).iloc[0]

    total = int(overview["total_incidents"])

    metrics = {
        "Recorded Incidents": total,
        "Countries / Territories":
            int(overview["total_countries"]),
        "Regions":
            int(overview["total_regions"]),
        "Years Represented":
            int(overview["years_represented"]),
    }

    if total == 0:
        return None

    limitations = [
        "The source dataset contains historical records "
        "from 1970 through 2017.",

        "The source dataset does not contain records for 1993.",

        "Historical incident frequency should not be "
        "interpreted as a prediction of current risk.",
    ]

    # Executive Overview and Temporal Trends.
    if page in (
        "Executive Overview",
        "Temporal Trends",
    ):

        data = annual_data(
            get_yearly_trends(**filters),
            filters,
            count_columns=["incidents"],
        )

        table = data[
            ["year", "incidents"]
        ].rename(columns={
            "year": "Year",
            "incidents": "Recorded Incidents",
        })

        chart = {
            "kind": "line",
            "data": data,
            "x": "year",
            "series": {
                "incidents": "Recorded Incidents",
            },
            "title": "Annual Recorded Incidents",
            "ylabel": "Incident Count",
        }

        findings = (
            f"The selected analytical scope contains "
            f"{total:,} recorded incidents across "
            f"{int(overview['years_represented'])} "
            "represented years."
        )

    # Geographic Analysis.
    elif page == "Geographic Analysis":

        data = get_regional_summary(**filters)

        data = data.sort_values("incidents")

        table = data[
            ["region", "incidents"]
        ].rename(columns={
            "region": "Region",
            "incidents": "Recorded Incidents",
        })

        chart = {
            "kind": "bar",
            "data": data,
            "x": "region",
            "series": {
                "incidents": "Recorded Incidents",
            },
            "title": "Recorded Incidents by Region",
            "ylabel": "Incident Count",
        }

        findings = (
            f"The selected records cover "
            f"{int(overview['total_regions'])} "
            "geographical regions and "
            f"{int(overview['total_countries'])} "
            "historical country or territory classifications."
        )

        limitations.append(
            "Historical geographical classifications "
            "may differ from current national boundaries."
        )

    # Group Attribution.
    elif page == "Group Attribution":

        summary = get_attribution_summary(
            **filters
        ).iloc[0]

        identified = int(summary["identified"])

        unknown = int(summary["unidentified"])

        rate = identified / total * 100

        metrics = {
            "Recorded Incidents": total,
            "Identified Attribution": identified,
            "Unknown Attribution": unknown,
            "Attribution Rate": f"{rate:.2f}%",
        }

        data = annual_data(
            get_attribution_by_year(**filters),
            filters,
        )

        data["attribution_rate"] = (
            data["identified"]
            / data["total_incidents"].where(
                data["total_incidents"] > 0
            )
            * 100
        )

        table = data[[
            "year",
            "total_incidents",
            "identified",
            "unidentified",
            "attribution_rate",
        ]].rename(columns={
            "year": "Year",
            "total_incidents": "Records",
            "identified": "Identified",
            "unidentified": "Unknown",
            "attribution_rate": "Coverage (%)",
        })

        chart = {
            "kind": "line",
            "data": data,
            "x": "year",
            "series": {
                "attribution_rate": "Attribution Coverage",
            },
            "title": "Historical Attribution Coverage",
            "ylabel": "Coverage (%)",
            "percentage": True,
        }

        findings = (
            f"Named attribution is available for "
            f"{identified:,} records ({rate:.2f}%). "
            f"Another {unknown:,} records have "
            "unidentified attribution."
        )

        limitations.append(
            "Recorded attribution does not independently "
            "establish responsibility."
        )

    # Casualty Analysis.
    elif page == "Casualty Analysis":

        summary = get_casualty_summary(
            **filters
        ).iloc[0]

        metrics = {
            "Recorded Incidents": total,
            "Reported Fatalities":
                summary["reported_fatalities"],
            "Reported Injuries":
                summary["reported_injuries"],
            "Average Known Fatalities":
                summary["average_known_fatalities"],
            "Average Known Injuries":
                summary["average_known_injuries"],
        }

        data = annual_data(
            get_impact_by_year(**filters),
            filters,
        )

        table = data[[
            "year",
            "incidents",
            "fatalities",
            "wounded",
        ]].rename(columns={
            "year": "Year",
            "incidents": "Records",
            "fatalities": "Reported Fatalities",
            "wounded": "Reported Injuries",
        })

        chart = {
            "kind": "line",
            "data": data,
            "x": "year",
            "series": {
                "fatalities": "Reported Fatalities",
                "wounded": "Reported Injuries",
            },
            "title": "Annual Reported Human Impact",
            "ylabel": "Reported Count",
        }

        fatality_pct = (
            summary["known_fatality_records"]
            / total * 100
        )

        injury_pct = (
            summary["known_injury_records"]
            / total * 100
        )

        findings = (
            f"Fatality information is available for "
            f"{fatality_pct:.2f}% of selected records. "
            f"Injury information is available for "
            f"{injury_pct:.2f}%."
        )

        limitations.append(
            "Reported totals exclude unknown values. "
            "Average values use records with known "
            "measurements as their denominator."
        )

    # Data Governance.
    elif page == "Data Governance":

        quality = get_data_quality(
            **filters
        ).iloc[0]

        fields = {
            "Unique Event IDs": "unique_event_ids",
            "Complete Dates": "complete_dates",
            "Valid Coordinates": "valid_coordinates",
            "Known Cities": "known_cities",
            "Known Attribution": "known_attribution",
            "Known Fatalities": "known_fatalities",
            "Known Injuries": "known_injuries",
        }

        data = pd.DataFrame([
            {
                "field": label,
                "available": int(quality[column]),
                "unavailable":
                    total - int(quality[column]),
                "coverage":
                    quality[column] / total * 100,
            }
            for label, column in fields.items()
        ])

        metrics = {
            "Selected Records": total,
            "Date Completeness":
                f"{quality['complete_dates'] / total * 100:.2f}%",
            "Coordinate Coverage":
                f"{quality['valid_coordinates'] / total * 100:.2f}%",
            "Attribution Coverage":
                f"{quality['known_attribution'] / total * 100:.2f}%",
        }

        table = data.rename(columns={
            "field": "Data Element",
            "available": "Available",
            "unavailable": "Unavailable",
            "coverage": "Coverage (%)",
        })

        chart = {
            "kind": "bar",
            "data": data,
            "x": "field",
            "series": {
                "coverage": "Completeness",
            },
            "title": "Data Completeness by Field",
            "ylabel": "Completeness (%)",
            "percentage": True,
        }

        lowest = data.loc[
            data["coverage"].idxmin()
        ]

        findings = (
            f"The lowest information coverage is "
            f"{lowest['field']} "
            f"({lowest['coverage']:.2f}%). "
            "This limitation should be considered "
            "when interpreting the analytical results."
        )

        limitations.append(
            "Completeness measurements assess information "
            "availability, not factual accuracy."
        )

    else:

        raise ValueError(
            f"Unsupported report page: {page}"
        )

    return {
        "metrics": metrics,
        "table": table,
        "chart": chart,
        "findings": findings,
        "limitations": limitations,
    }


# ==========================================
# HIGH-RESOLUTION CHART GENERATION
# ==========================================

def generate_chart(specification, filters):
    """Generate a white-background PNG chart at 300 DPI."""

    with CHART_LOCK:

        data = specification["data"]

        figure = Figure(
            figsize=(10, 5.5),
            facecolor="white",
        )

        FigureCanvasAgg(figure)

        axis = figure.subplots()

        palette = [BLUE, TEAL, NAVY]

        series = specification["series"]

        axis.set_facecolor("white")

        if specification["kind"] == "line":

            for index, (column, label) in enumerate(
                series.items()
            ):

                axis.plot(
                    data[specification["x"]],
                    data[column],
                    color=palette[index % len(palette)],
                    linewidth=2,
                    marker="o",
                    markersize=3,
                    label=label,
                )

            axis.set_xlabel("Year")

            axis.set_ylabel(
                specification["ylabel"]
            )

            if filters["start_year"] == filters["end_year"]:

                year = filters["start_year"]

                axis.set_xlim(year - 0.5, year + 0.5)
                axis.set_xticks([year])

            if specification.get("percentage"):

                axis.set_ylim(0, 100)

            else:

                axis.set_ylim(bottom=0)

            if len(series) > 1:

                axis.legend(
                    loc="best",
                    frameon=False,
                )

        else:

            column = next(iter(series))

            axis.barh(
                data[specification["x"]],
                data[column],
                color=BLUE,
            )

            axis.set_xlabel(
                specification["ylabel"]
            )

            if specification.get("percentage"):

                axis.set_xlim(0, 100)

            else:

                axis.set_xlim(left=0)

        axis.set_title(
            specification["title"],
            fontsize=15,
            fontweight="bold",
            color=NAVY,
            pad=18,
        )

        axis.set_axisbelow(True)

        axis.grid(
            axis=(
                "y"
                if specification["kind"] == "line"
                else "x"
            ),
            color="#E2E8F0",
            linewidth=0.7,
        )

        axis.spines["top"].set_visible(False)

        axis.spines["right"].set_visible(False)

        figure.text(
            0.02,
            0.015,
            (
                f"Source: Global Terrorism Database | "
                f"{filters['start_year']}-"
                f"{filters['end_year']}"
            ),
            fontsize=8,
            color=GRAY,
        )

        figure.tight_layout(
            rect=[0, 0.05, 1, 1]
        )

        buffer = BytesIO()

        figure.savefig(
            buffer,
            format="png",
            dpi=300,
            bbox_inches="tight",
            facecolor="white",
        )

        result = buffer.getvalue()

        buffer.close()

        figure.clear()

        return result


# ==========================================
# PDF TABLE FORMATTING
# ==========================================

def create_pdf_table(data, header=True):
    """Create a formatted PDF table with wrapped text."""

    style = ParagraphStyle(
        "TableCell",
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor(NAVY),
    )

    header_style = ParagraphStyle(
        "TableHeader",
        parent=style,
        fontName="Helvetica-Bold",
        textColor=colors.white,
    )

    rows = []

    for index, row in enumerate(data):

        rows.append([
            Paragraph(
                escape(str(value)),
                header_style
                if header and index == 0
                else style,
            )
            for value in row
        ])

    column_count = len(data[0])

    table = Table(
        rows,
        colWidths=[
            504 / column_count
        ] * column_count,
        repeatRows=1 if header else 0,
    )

    table_styles = [
        (
            "VALIGN",
            (0, 0),
            (-1, -1),
            "TOP",
        ),
        (
            "LEFTPADDING",
            (0, 0),
            (-1, -1),
            8,
        ),
        (
            "RIGHTPADDING",
            (0, 0),
            (-1, -1),
            8,
        ),
        (
            "TOPPADDING",
            (0, 0),
            (-1, -1),
            7,
        ),
        (
            "BOTTOMPADDING",
            (0, 0),
            (-1, -1),
            7,
        ),
        (
            "ROWBACKGROUNDS",
            (0, 1 if header else 0),
            (-1, -1),
            [
                colors.white,
                colors.HexColor(LIGHT),
            ],
        ),
        (
            "LINEBELOW",
            (0, 0),
            (-1, -1),
            0.3,
            colors.HexColor("#CBD5E1"),
        ),
    ]

    if header:

        table_styles.append((
            "BACKGROUND",
            (0, 0),
            (-1, 0),
            colors.HexColor(NAVY),
        ))

    table.setStyle(
        TableStyle(table_styles)
    )

    return table


# ==========================================
# PDF HEADER AND FOOTER
# ==========================================

def draw_page_footer(canvas, document):
    """Add consistent source information and page numbers."""

    canvas.saveState()

    width, height = letter

    canvas.setStrokeColor(
        colors.HexColor("#CBD5E1")
    )

    canvas.line(
        54,
        40,
        width - 54,
        40,
    )

    canvas.setFont("Helvetica", 8)

    canvas.setFillColor(
        colors.HexColor(GRAY)
    )

    canvas.drawString(
        54,
        27,
        "GTD Analytics | Historical Research",
    )

    canvas.drawRightString(
        width - 54,
        27,
        f"Page {document.page}",
    )

    canvas.restoreState()


# ==========================================
# PDF REPORT GENERATION
# ==========================================

def generate_pdf(page, filters, content, chart_bytes):
    """Generate a formatted analytical PDF report."""

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=54,
        leftMargin=54,
        topMargin=45,
        bottomMargin=55,
        title=f"GTD Analytics - {page}",
        author="GTD Analytics",
    )

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            fontName="Helvetica-Bold",
            fontSize=23,
            leading=28,
            textColor=colors.HexColor(NAVY),
            spaceAfter=8,
        )
    )

    styles.add(
        ParagraphStyle(
            name="ReportHeading",
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=colors.HexColor(NAVY),
            spaceBefore=15,
            spaceAfter=9,
        )
    )

    styles.add(
        ParagraphStyle(
            name="ReportBody",
            fontName="Helvetica",
            fontSize=10,
            leading=15,
            textColor=colors.HexColor("#334155"),
        )
    )

    story = []

    def add_body(value):

        story.append(
            Paragraph(
                escape(str(value)),
                styles["ReportBody"],
            )
        )

    def add_heading(value):

        story.append(
            Paragraph(
                escape(str(value)),
                styles["ReportHeading"],
            )
        )

    # Report title.
    story.append(
        Paragraph(
            "GTD Analytics",
            styles["ReportTitle"],
        )
    )

    add_heading(page)

    add_body(
        "Historical Analytical Report"
    )

    add_body(
        "Generated: "
        + datetime.now().astimezone().strftime(
            "%B %d, %Y | %I:%M %p %Z"
        )
    )

    story.append(Spacer(1, 10))

    # Selected analytical scope.
    add_heading("1. Analytical Scope")

    scope = [
        ["Filter", "Selected Value"],
        [
            "Year Range",
            (
                f"{filters['start_year']} - "
                f"{filters['end_year']}"
            ),
        ],
        [
            "Region",
            filters["region"] or "All Regions",
        ],
        [
            "Country / Territory",
            filters["country"] or "All Countries",
        ],
    ]

    story.append(
        create_pdf_table(scope)
    )

    # Key performance indicators.
    add_heading("2. Summary Measurements")

    metrics = [
        ["Measurement", "Value"]
    ]

    for label, value in content["metrics"].items():

        metrics.append([
            label,
            format_value(value),
        ])

    story.append(
        create_pdf_table(metrics)
    )

    # Findings.
    add_heading("3. Key Findings")

    add_body(
        content["findings"]
    )

    # Chart.
    add_heading("4. Analytical Visualization")

    image = Image(
        BytesIO(chart_bytes)
    )

    aspect_ratio = (
        image.imageHeight
        / image.imageWidth
    )

    image.drawWidth = 490

    image.drawHeight = (
        490 * aspect_ratio
    )

    if image.drawHeight > 330:

        image.drawHeight = 330

        image.drawWidth = (
            330 / aspect_ratio
        )

    story.append(image)

    # Data table.
    add_heading("5. Analytical Summary")

    table_data = content["table"]

    rows = [
        list(table_data.columns)
    ]

    for row in table_data.itertuples(
        index=False,
        name=None,
    ):

        rows.append([
            format_value(value)
            for value in row
        ])

    story.append(
        create_pdf_table(rows)
    )

    # Methodological limitations.
    add_heading("6. Data Limitations")

    for limitation in content["limitations"]:

        add_body("- " + limitation)

        story.append(Spacer(1, 5))

    # Source.
    add_heading("7. Data Source")

    add_body(
        "Global Terrorism Database (GTD), "
        "historical dataset covering 1970-2017."
    )

    add_body(
        "Data retrieved from the project's Neo4j "
        "graph database using parameterized "
        "analytical queries."
    )

    document.build(
        story,
        onFirstPage=draw_page_footer,
        onLaterPages=draw_page_footer,
    )

    result = buffer.getvalue()

    buffer.close()

    return result


# ==========================================
# STREAMLIT EXPORT INTERFACE
# ==========================================

def render_exports(page, filters):
    """Render on-demand report and chart exports."""

    st.divider()

    st.subheader("Export Analysis")

    st.caption(
        "Generate a PDF analytical report and a "
        "high-resolution PNG chart based on the "
        "current page and global filters."
    )

    signature = (
        page,
        filters["start_year"],
        filters["end_year"],
        filters["region"],
        filters["country"],
    )

    existing = st.session_state.get(
        "gtd_generated_export"
    )

    # Never show an export generated for another scope.
    if existing and existing["signature"] != signature:

        st.session_state.pop(
            "gtd_generated_export",
            None,
        )

    if st.button(
        "Generate PDF Report & Chart",
        key="generate_analytical_report",
        width="stretch",
    ):

        try:

            with st.spinner(
                "Generating analytical report..."
            ):

                content = get_report_content(
                    page,
                    filters,
                )

                if content is None:

                    st.session_state.pop(
                        "gtd_generated_export",
                        None,
                    )

                    st.info(
                        "No records match the selected "
                        "filters. Report generation "
                        "is unavailable."
                    )

                    return

                chart_bytes = generate_chart(
                    content["chart"],
                    filters,
                )

                pdf_bytes = generate_pdf(
                    page,
                    filters,
                    content,
                    chart_bytes,
                )

                filename = (
                    "gtd_"
                    + page.lower().replace(" ", "_")
                    + "_"
                    + str(filters["start_year"])
                    + "_"
                    + str(filters["end_year"])
                )

                st.session_state[
                    "gtd_generated_export"
                ] = {
                    "signature": signature,
                    "pdf": pdf_bytes,
                    "chart": chart_bytes,
                    "filename": filename,
                }

            st.success(
                "Your analytical report and chart "
                "are ready to download."
            )

        except Exception as error:

            st.session_state.pop(
                "gtd_generated_export",
                None,
            )

            st.error(
                "Unable to generate the report. "
                f"Error type: {type(error).__name__}"
            )

            return

    export = st.session_state.get(
        "gtd_generated_export"
    )

    if export and export["signature"] == signature:

        left, right = st.columns(2)

        with left:

            st.download_button(
                "Download PDF Report",
                data=export["pdf"],
                file_name=export["filename"] + ".pdf",
                mime="application/pdf",
                key="download_analytical_pdf",
                width="stretch",
                on_click="ignore",
            )

        with right:

            st.download_button(
                "Download Chart (PNG)",
                data=export["chart"],
                file_name=export["filename"] + ".png",
                mime="image/png",
                key="download_analytical_png",
                width="stretch",
                on_click="ignore",
            )
