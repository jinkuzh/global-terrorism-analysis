"""
GTD Analytics - Data Quality and Governance

Provides data completeness analysis, graph inventory,
data lineage, technical metadata, and validation evidence.

References:
- docs/cleansing_report.md
- docs/database_design.md
- docs/profiling_report.md
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from .queries import (
    get_data_quality,
    get_database_inventory,
)

from .styles import (
    page_header,
    section_header,
)

from .visualizations import completeness_chart


PROJECT_ROOT = Path(__file__).resolve().parents[1]


# Previously verified implementation baseline.
BASELINE = {
    "source_records": 181691,
    "source_columns": 135,
    "selected_columns": 28,
    "derived_columns": 4,
    "cleansed_columns": 32,
    "nodes": 242273,
    "relationships": 1250279,
    "node_labels": 10,
    "relationship_types": 11,
    "cleansing_checks": 20,
    "backend_tests": 56,
}


# ==========================================
# REUSABLE TABLE AND EXPORT FUNCTION
# ==========================================

def display_table(data, columns=None, height=None, alt=None):
    """Display a consistently formatted data table."""

    display = data.rename(columns=columns or {})

    options = {
        "hide_index": True,
        "width": "stretch",
    }

    if height is not None:
        options["height"] = height

    if alt is not None:
        options["alt"] = alt

    st.dataframe(display, **options)


def export_csv(label, data, filename, key):
    """Export analytical results as a CSV file."""

    st.download_button(
        label,
        data=data.to_csv(index=False),
        file_name=filename,
        mime="text/csv",
        key=key,
    )


# ==========================================
# DATA LINEAGE DIAGRAM
# ==========================================

def render_lineage_diagram():
    """Render the data lineage diagram directly as HTML."""

    stages = [
        (
            "01",
            "Source",
            "Raw GTD CSV",
            "135 columns",
        ),
        (
            "02",
            "Profiling",
            "Python / Pandas",
            "Data assessment",
        ),
        (
            "03",
            "Cleansing",
            "28 + 4 fields",
            "Validated CSV",
        ),
        (
            "04",
            "Destination",
            "Neo4j Graph",
            "10 node labels",
        ),
        (
            "05",
            "Consumption",
            "Streamlit / Plotly",
            "Interactive BI",
        ),
    ]

    cards = []

    for index, stage in enumerate(stages):

        number, title, description, detail = stage

        if index > 0:

            cards.append(
                '<div class="gtd-lineage-arrow">'
                '&#8594;</div>'
            )

        active_class = (
            " gtd-lineage-active"
            if index == len(stages) - 1
            else ""
        )

        cards.append(
            f"""
            <div class="gtd-lineage-card{active_class}">
                <div class="gtd-lineage-number">
                    {number}
                </div>
                <div class="gtd-lineage-title">
                    {title}
                </div>
                <div class="gtd-lineage-description">
                    {description}
                </div>
                <div class="gtd-lineage-detail">
                    {detail}
                </div>
            </div>
            """
        )

    css = """
    <style>

    .gtd-lineage-container {
        display: flex;
        align-items: stretch;
        justify-content: center;
        gap: 10px;
        margin: 20px 0;
        width: 100%;
    }

    .gtd-lineage-card {
        flex: 1;
        min-width: 0;
        min-height: 155px;
        padding: 18px 10px;
        background: #151F32;
        border: 1px solid #29364D;
        border-radius: 12px;
        text-align: center;
        box-sizing: border-box;
    }

    .gtd-lineage-active {
        background: #253C55;
        border-color: #60A5FA;
    }

    .gtd-lineage-number {
        color: #60A5FA;
        font-size: 13px;
        font-weight: 700;
        letter-spacing: 2px;
        margin-bottom: 12px;
    }

    .gtd-lineage-title {
        color: #F1F5F9;
        font-size: 17px;
        font-weight: 700;
        margin-bottom: 12px;
    }

    .gtd-lineage-description {
        color: #CBD5E1;
        font-size: 12px;
        margin-bottom: 6px;
    }

    .gtd-lineage-detail {
        color: #94A3B8;
        font-size: 11px;
    }

    .gtd-lineage-arrow {
        display: flex;
        align-items: center;
        justify-content: center;
        color: #60A5FA;
        font-size: 24px;
        font-weight: 600;
    }

    @media (max-width: 850px) {

        .gtd-lineage-container {
            flex-direction: column;
        }

        .gtd-lineage-card {
            min-height: 110px;
        }

        .gtd-lineage-arrow {
            transform: rotate(90deg);
            min-height: 25px;
        }

    }

    </style>
    """

    html = (
        css
        + '<div class="gtd-lineage-container">'
        + "".join(cards)
        + "</div>"
    )

    # Render HTML directly without Markdown interpretation.
    st.html(html)


# ==========================================
# DATA GOVERNANCE PAGE
# ==========================================

def render_governance(filters):
    """Render the data quality and governance dashboard."""

    page_header(
        "Data Quality & Governance",
        "Evaluate information completeness, transformation "
        "integrity, database structure, and data lineage."
    )

    quality = get_data_quality(**filters).iloc[0]

    inventory = get_database_inventory()

    nodes = inventory["nodes"]
    relationships = inventory["relationships"]

    total = int(quality["total_records"])

    total_nodes = int(nodes["total"].sum())

    total_relationships = int(
        relationships["total"].sum()
    )

    st.sidebar.success("Database query successful")

    # ==========================================
    # LIVE DATABASE KPI CARDS
    # ==========================================

    k1, k2, k3, k4 = st.columns(4)

    k1.metric(
        "Graph Nodes",
        f"{total_nodes:,}"
    )

    k2.metric(
        "Graph Relationships",
        f"{total_relationships:,}"
    )

    k3.metric(
        "Node Labels",
        f"{len(nodes):,}"
    )

    k4.metric(
        "Relationship Types",
        f"{len(relationships):,}"
    )

    st.caption(
        "These indicators represent the entire Neo4j "
        "database and are not restricted by the "
        "analytical filters."
    )

    st.divider()

    (
        completeness_tab,
        inventory_tab,
        lineage_tab,
        validation_tab,
    ) = st.tabs([
        "Data Completeness",
        "Graph Inventory",
        "Data Lineage & Metadata",
        "Validation & Limitations",
    ])

    # ==========================================
    # 1. DATA COMPLETENESS
    # ==========================================

    with completeness_tab:

        section_header(
            "Information Completeness",
            "Evaluate the availability of information "
            "within the selected analytical scope."
        )

        if total == 0:

            st.info(
                "No records match the selected filters. "
                "Completeness percentages are unavailable."
            )

        else:

            fields = {
                "Unique Event IDs": "unique_event_ids",
                "Complete Dates": "complete_dates",
                "Valid Coordinates": "valid_coordinates",
                "Known Cities": "known_cities",
                "Known Attribution": "known_attribution",
                "Known Fatalities": "known_fatalities",
                "Known Injuries": "known_injuries",
            }

            coverage = pd.DataFrame([
                {
                    "field": label,
                    "total_records": total,
                    "known_records": int(quality[column]),
                    "missing_records": (
                        total - int(quality[column])
                    ),
                    "completeness": (
                        quality[column] / total * 100
                    ),
                }
                for label, column in fields.items()
            ])

            q1, q2, q3 = st.columns(3)

            q1.metric(
                "Date Completeness",
                f"{quality['complete_dates'] / total * 100:.2f}%"
            )

            q2.metric(
                "Coordinate Coverage",
                f"{quality['valid_coordinates'] / total * 100:.2f}%"
            )

            q3.metric(
                "Attribution Coverage",
                f"{quality['known_attribution'] / total * 100:.2f}%"
            )

            figure = completeness_chart(
                coverage,
                title="Data Availability by Field",
            )

            # Dynamic data quality finding.
            lowest = coverage.loc[
                coverage["completeness"].idxmin()
            ]

            st.plotly_chart(
                figure,
                width="stretch",
                key="governance_completeness",
                alt=(
                    f"Data availability by field, lowest in "
                    f"{lowest['field']} ({lowest['completeness']:.0f}%)"
                ),
            )

            st.info(
                f"Lowest information coverage: "
                f"{lowest['field']} "
                f"({lowest['completeness']:.2f}%). "
                "Consider this limitation when interpreting "
                "the selected analytical results."
            )

            section_header("Data Completeness Summary")

            display = coverage.copy()

            display["completeness"] = (
                display["completeness"].round(2)
            )

            display_table(
                display,
                columns={
                    "field": "Data Element",
                    "total_records": "Total Records",
                    "known_records": "Available / Unique",
                    "missing_records": "Missing / Non-unique",
                    "completeness": "Completeness (%)",
                },
                alt="Data completeness by element, with missing record counts",
            )

            st.caption(
                "The Event ID measure checks uniqueness "
                "and availability. Other indicators measure "
                "information availability, not factual accuracy."
            )

            export_csv(
                "Download Data Completeness Report",
                display,
                "gtd_data_completeness.csv",
                "governance_export_completeness",
            )

    # ==========================================
    # 2. GRAPH INVENTORY
    # ==========================================

    with inventory_tab:

        section_header(
            "Live Graph Inventory",
            "Compare the current database structure "
            "with the previously validated baseline."
        )

        comparison = pd.DataFrame([
            {
                "component": "Total Nodes",
                "baseline": BASELINE["nodes"],
                "actual": total_nodes,
            },
            {
                "component": "Total Relationships",
                "baseline": BASELINE["relationships"],
                "actual": total_relationships,
            },
            {
                "component": "Node Labels",
                "baseline": BASELINE["node_labels"],
                "actual": len(nodes),
            },
            {
                "component": "Relationship Types",
                "baseline": BASELINE["relationship_types"],
                "actual": len(relationships),
            },
        ])

        comparison["status"] = comparison.apply(
            lambda row: (
                "MATCH"
                if row["baseline"] == row["actual"]
                else "REVIEW"
            ),
            axis=1,
        )

        if comparison["status"].eq("MATCH").all():

            st.success(
                "All four graph inventory measurements "
                "match the verified baseline."
            )

        else:

            st.warning(
                "The current graph differs from the "
                "previously verified baseline."
            )

        display_table(
            comparison,
            columns={
                "component": "Component",
                "baseline": "Verified Baseline",
                "actual": "Live Database",
                "status": "Status",
            },
            alt=(
                "Graph inventory versus verified baseline, "
                f"status {'all matching' if comparison['status'].eq('MATCH').all() else 'needs review'}"
            ),
        )

        st.caption(
            "Matching inventory totals do not replace "
            "relationship-level or record-level testing."
        )

        left, right = st.columns(2)

        with left:

            section_header("Node Inventory")

            display_table(
                nodes,
                columns={
                    "node_label": "Node Label",
                    "total": "Node Count",
                },
                height=430,
                alt="Live node counts by label, Incident is the largest",
            )

            export_csv(
                "Download Node Inventory",
                nodes,
                "gtd_node_inventory.csv",
                "governance_export_nodes",
            )

        with right:

            section_header("Relationship Inventory")

            display_table(
                relationships,
                columns={
                    "relationship_type": "Relationship Type",
                    "total": "Relationship Count",
                },
                height=430,
                alt="Live relationship counts by type",
            )

            export_csv(
                "Download Relationship Inventory",
                relationships,
                "gtd_relationship_inventory.csv",
                "governance_export_relationships",
            )

        # Source-to-database record reconciliation.
        incident_count = int(
            nodes.loc[
                nodes["node_label"] == "Incident",
                "total"
            ].sum()
        )

        retention = (
            incident_count
            / BASELINE["source_records"]
            * 100
        )

        st.divider()

        section_header(
            "Source-to-Database Reconciliation"
        )

        r1, r2, r3 = st.columns(3)

        r1.metric(
            "Original Source Records",
            f"{BASELINE['source_records']:,}"
        )

        r2.metric(
            "Current Incident Nodes",
            f"{incident_count:,}"
        )

        r3.metric(
            "Record Count Ratio",
            f"{retention:.2f}%"
        )

        if incident_count == BASELINE["source_records"]:

            st.success(
                "The live Incident count matches "
                "the original source record count."
            )

        else:

            st.warning(
                "The live Incident count differs "
                "from the original source count."
            )

        st.caption(
            "This comparison verifies record counts. "
            "The automated cleansing tests separately "
            "verify Event ID preservation."
        )

    # ==========================================
    # 3. DATA LINEAGE AND METADATA
    # ==========================================

    with lineage_tab:

        section_header(
            "Data Lineage",
            "Understand how source information flows "
            "through the analytical architecture."
        )

        # Corrected HTML rendering.
        render_lineage_diagram()

        lineage = pd.DataFrame([
            {
                "stage": "Source",
                "implementation":
                    "globalterrorismdb_0718dist.csv",
                "output":
                    "181,691 rows; 135 columns",
            },
            {
                "stage": "Profiling",
                "implementation":
                    "scripts/profile_gtd.py",
                "output":
                    "Missing-value and uniqueness assessment",
            },
            {
                "stage": "Cleansing",
                "implementation":
                    "scripts/clean_gtd.py",
                "output":
                    "181,691 rows; 32 columns",
            },
            {
                "stage": "Database Loading",
                "implementation":
                    "scripts/load_neo4j.py",
                "output":
                    "Validated Neo4j graph",
            },
            {
                "stage": "Consumption",
                "implementation":
                    "dashboard/app.py",
                "output":
                    "Interactive analytical dashboard",
            },
        ])

        display_table(
            lineage,
            columns={
                "stage": "Stage",
                "implementation": "Implementation",
                "output": "Output",
            },
            alt="Data lineage from source CSV to the dashboard",
        )

        # ==========================================
        # DATA TRANSFORMATION SUMMARY
        # ==========================================

        st.divider()

        section_header("Data Transformation Summary")

        t1, t2, t3, t4 = st.columns(4)

        t1.metric(
            "Source Columns",
            BASELINE["source_columns"]
        )

        t2.metric(
            "Selected Columns",
            BASELINE["selected_columns"]
        )

        t3.metric(
            "Derived Columns",
            BASELINE["derived_columns"]
        )

        t4.metric(
            "Cleansed Columns",
            BASELINE["cleansed_columns"]
        )

        derived_fields = pd.DataFrame([
            {
                "field": "event_date",
                "purpose":
                    "Standardized complete calendar date",
                "destination": "Date.value",
            },
            {
                "field": "city_provstate",
                "purpose":
                    "Standardized province or state",
                "destination": "City.provstate",
            },
            {
                "field": "city_key",
                "purpose":
                    "Unique geographical city identifier",
                "destination": "City.key",
            },
            {
                "field": "weapon_name",
                "purpose":
                    "Normalized categorical label",
                "destination": "WeaponType.name",
            },
        ])

        display_table(
            derived_fields,
            columns={
                "field": "Derived Field",
                "purpose": "Transformation Purpose",
                "destination": "Graph Destination",
            },
            alt="Derived fields and their graph destinations",
        )

        # ==========================================
        # TECHNICAL METADATA
        # ==========================================

        section_header(
            "Technical Metadata Reference",
            "Selected metadata used by the dashboard."
        )

        metadata = pd.DataFrame([
            (
                "eventid",
                "Incident.eventid",
                "Integer",
                "Unique incident identifier",
            ),
            (
                "iyear",
                "Year.value",
                "Integer",
                "Recorded calendar year",
            ),
            (
                "event_date",
                "Date.value",
                "Date",
                "Complete calendar date",
            ),
            (
                "country_txt",
                "Country.name",
                "String",
                "Historical country classification",
            ),
            (
                "region_txt",
                "Region.name",
                "String",
                "Geographical region",
            ),
            (
                "city",
                "City.name",
                "String",
                "Recorded city name",
            ),
            (
                "city_key",
                "City.key",
                "String",
                "Unique composite city identifier",
            ),
            (
                "latitude / longitude",
                "Incident.location",
                "Point",
                "Validated geographical coordinates",
            ),
            (
                "gname",
                "Group.name",
                "String",
                "Primary named attribution",
            ),
            (
                "nkill",
                "Incident.nkill",
                "Float / Null",
                "Reported fatalities",
            ),
            (
                "nwound",
                "Incident.nwound",
                "Float / Null",
                "Reported injuries",
            ),
        ], columns=[
            "source_field",
            "graph_destination",
            "data_type",
            "business_definition",
        ])

        display_table(
            metadata,
            columns={
                "source_field": "Source Field",
                "graph_destination": "Graph Destination",
                "data_type": "Data Type",
                "business_definition": "Business Definition",
            },
            alt="Dashboard metadata reference, source field to graph destination",
        )

        st.caption(
            "This is a dashboard metadata reference, "
            "not the complete project data dictionary."
        )

        export_csv(
            "Download Technical Metadata",
            metadata,
            "gtd_dashboard_metadata.csv",
            "governance_export_metadata",
        )

    # ==========================================
    # 4. VALIDATION AND LIMITATIONS
    # ==========================================

    with validation_tab:

        section_header(
            "Recorded Validation Evidence",
            "Previously recorded results from the "
            "cleansing and revised database test processes."
        )

        v1, v2, v3, v4 = st.columns(4)

        v1.metric(
            "Embedded Cleansing Checks",
            "20 / 20"
        )

        v2.metric(
            "Automated Backend Tests",
            "56 / 56"
        )

        v3.metric(
            "Dashboard Integration / UAT",
            "30 / 30"
        )

        v4.metric(
            "Failed / Skipped Tests",
            "0 / 0"
        )

        validation = pd.DataFrame([
            {
                "category":
                    "Embedded cleansing assertions",
                "passed": 20,
                "total": 20,
                "status": "PASS",
            },
            {
                "category":
                    "Data cleansing pytest tests",
                "passed": 20,
                "total": 20,
                "status": "PASS",
            },
            {
                "category":
                    "Neo4j integration tests",
                "passed": 36,
                "total": 36,
                "status": "PASS",
            },
            {
                "category":
                    "Dashboard integration / UAT",
                "passed": 30,
                "total": 30,
                "status": "PASS",
            },
        ])

        display_table(
            validation,
            columns={
                "category": "Validation Category",
                "passed": "Passed",
                "total": "Total",
                "status": "Recorded Status",
            },
            alt="Recorded validation results, all categories passing",
        )

        st.caption(
            "Recorded backend validation: December 6, 2026. "
            "56 pytest tests passed in 6.92 seconds. "
            "The 20 embedded cleansing assertions are "
            "separate from the 56 pytest tests. "
            "Dashboard integration / UAT (connectivity, filters, "
            "totals, usability) recorded December 7, 2026: "
            "30 / 30 checks passed."
        )

        st.info(
            "These are historical implementation results. "
            "Opening this page does not rerun the test suite "
            "or establish that dashboard UAT has passed."
        )

        section_header("Supporting Documentation")

        reports = {
            "Data Profiling Report":
                "profiling_report.md",
            "Data Cleansing Report":
                "cleansing_report.md",
            "Database Design Document":
                "database_design.md",
            "Dashboard Integration / UAT Report":
                "dashboard_uat_report.md",
        }

        for label, filename in reports.items():

            path = PROJECT_ROOT / "docs" / filename

            if path.is_file():

                st.download_button(
                    f"Download {label}",
                    data=path.read_bytes(),
                    file_name=filename,
                    mime="text/markdown",
                    key=f"governance_report_{filename}",
                )

            else:

                st.caption(
                    f"{label} is unavailable "
                    "in the local docs directory."
                )

        st.divider()

        section_header("Known Data Limitations")

        limitations = pd.DataFrame([
            {
                "issue": "Historical coverage",
                "limitation":
                    "1993 is absent from the source dataset.",
                "handling":
                    "Preserve as missing coverage, not zero.",
            },
            {
                "issue": "Incomplete dates",
                "limitation":
                    "Some incidents have no complete date.",
                "handling":
                    "Retain annual records; exclude from "
                    "complete-date monthly analysis.",
            },
            {
                "issue": "Unknown attribution",
                "limitation":
                    "Some records lack named attribution.",
                "handling":
                    "Keep unknown information distinct.",
            },
            {
                "issue": "Missing casualty values",
                "limitation":
                    "Fatality or injury values may be absent.",
                "handling":
                    "Preserve nulls; use known-value "
                    "denominators for averages.",
            },
            {
                "issue": "Historical geography",
                "limitation":
                    "Historical country names may not "
                    "match modern map boundaries.",
                "handling":
                    "Preserve original classifications.",
            },
            {
                "issue": "Coordinate accuracy",
                "limitation":
                    "Valid ranges do not establish "
                    "factual location accuracy.",
                "handling":
                    "Exclude invalid coordinate pairs "
                    "without dropping records.",
            },
            {
                "issue": "Historical interpretation",
                "limitation":
                    "The dataset ends in 2017.",
                "handling":
                    "Do not interpret historical counts "
                    "as predictions of current risk.",
            },
        ])

        display_table(
            limitations,
            columns={
                "issue": "Quality Issue",
                "limitation": "Limitation",
                "handling": "Project Handling",
            },
            height=380,
            alt="Known data quality limitations and how the project handles them",
        )

        export_csv(
            "Download Known Limitations",
            limitations,
            "gtd_known_limitations.csv",
            "governance_export_limitations",
        )

    st.divider()

    st.caption(
        "Data governance supports transparent analytical "
        "interpretation, reproducibility, and responsible "
        "use of historical information."
    )
