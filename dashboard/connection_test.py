import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load database configuration from the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

URI = os.getenv("NEO4J_URI")
USER = os.getenv("NEO4J_USER")
PASSWORD = os.getenv("NEO4J_PASSWORD")
DATABASE = os.getenv("NEO4J_DATABASE", "gtd")

# Configure the Streamlit page.
st.set_page_config(
    page_title="GTD - Database Connectivity Test",
    page_icon="📊",
    layout="wide"
)

st.title("GTD - Database Connectivity Test")

st.write(
    "This application verifies connectivity between "
    "Streamlit and the Neo4j graph database."
)

# Validate the database configuration.
if not all([URI, USER, PASSWORD, DATABASE]):
    st.error("Missing Neo4j configuration. Check the .env file.")
    st.stop()

try:
    # Establish a connection to Neo4j.
    with GraphDatabase.driver(
        URI, auth=(USER, PASSWORD)
    ) as driver:

        driver.verify_connectivity()

        # Execute a read-only query.
        records, _, _ = driver.execute_query(
            "MATCH (i:Incident) RETURN count(i) AS total",
            database_=DATABASE,
            routing_="r"
        )

        total_incidents = records[0]["total"]

    st.success("Streamlit successfully connected to Neo4j.")

    st.metric("Total Incident Records", f"{total_incidents:,}")

    st.write("Target database:", DATABASE)

    # Validate the retrieved incident count.
    if total_incidents == 181691:
        st.success("Data validation: PASS")
    else:
        st.warning("Data validation: Unexpected incident count.")

except Exception as error:
    st.error(f"Database connection or query failed: {type(error).__name__}")
