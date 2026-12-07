"""Shared database-driven filters and explicit year-range validation."""

import streamlit as st

from .queries import get_filter_options


@st.cache_data(ttl=300)
def load_filter_options():
    """Cache available analytical filter options."""
    return get_filter_options()


def reset_filters():
    """Restore the default analytical scope before widgets are rendered."""
    for key in (
        "year_range", "start_year_input", "end_year_input",
        "selected_region", "selected_country",
    ):
        st.session_state.pop(key, None)


def validate_year_range(start_text, end_text, min_year, max_year):
    """Return validated integer years, or raise a user-friendly error."""
    start_text = str(start_text).strip()
    end_text = str(end_text).strip()
    if not start_text or not end_text:
        raise ValueError("Enter both a start year and an end year.")
    if not all(text.isascii() and text.isdigit() and len(text) == 4
               for text in (start_text, end_text)):
        raise ValueError("Enter valid four-digit years (e.g. 2000).")
    start_year, end_year = int(start_text), int(end_text)
    if not (min_year <= start_year <= max_year and
            min_year <= end_year <= max_year):
        raise ValueError(f"Years must be between {min_year} and {max_year}.")
    if start_year > end_year:
        raise ValueError("Start year must be earlier than or equal to end year.")
    return start_year, end_year


def render_filters():
    """Render global filters and stop analysis when the input is invalid."""
    options = load_filter_options()
    years = options["years"]
    regions = options["regions"]
    locations = options["locations"]

    if not years:
        st.sidebar.error("No historical records available.")
        st.stop()

    min_year, max_year = int(min(years)), int(max(years))

    st.sidebar.divider()
    st.sidebar.subheader("Analysis Filters")
    st.sidebar.button(
        "Reset all filters", on_click=reset_filters,
        width="stretch", key="reset_analysis_filters",
    )

    st.sidebar.markdown("**Year Range**")
    start_col, end_col = st.sidebar.columns(2)
    start_text = start_col.text_input(
        "From", value=str(min_year), key="start_year_input",
    )
    end_text = end_col.text_input(
        "To", value=str(max_year), key="end_year_input",
    )
    st.sidebar.caption(f"Available years: {min_year}–{max_year}")

    region = st.sidebar.selectbox(
        "Region", ["All Regions"] + regions, key="selected_region",
    )
    if region == "All Regions":
        available_countries = locations
    else:
        available_countries = locations[locations["region"] == region]

    countries = sorted(available_countries["country"].unique().tolist())
    country_options = ["All Countries"] + countries
    if st.session_state.get("selected_country") not in country_options:
        st.session_state["selected_country"] = "All Countries"
    country = st.sidebar.selectbox(
        "Country / Territory", country_options, key="selected_country",
    )

    # Validate before sending any analytical query to Neo4j.
    try:
        start_year, end_year = validate_year_range(
            start_text, end_text, min_year, max_year,
        )
    except ValueError as error:
        st.sidebar.error(str(error))
        st.warning("Correct the year range in the sidebar to view results.")
        st.stop()

    st.sidebar.divider()
    st.sidebar.caption("CURRENT ANALYTICAL SCOPE")
    st.sidebar.write(f"Period: {start_year}–{end_year}")
    st.sidebar.write(f"Region: {region}")
    st.sidebar.write(f"Country: {country}")

    if start_year <= 1993 <= end_year:
        st.sidebar.warning("The source dataset does not contain records for 1993.")

    return {
        "start_year": start_year,
        "end_year": end_year,
        "region": None if region == "All Regions" else region,
        "country": None if country == "All Countries" else country,
    }
