"""
GTD Analytics - Optimized Neo4j Connection

Provides persistent database connectivity, connection
pooling, analytical query caching, and performance
monitoring for the Streamlit dashboard.
"""

import os
import atexit
from pathlib import Path
from time import perf_counter

import pandas as pd
import streamlit as st

from dotenv import load_dotenv
from neo4j import GraphDatabase


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")


def get_config():
    """Retrieve and validate Neo4j connection settings."""

    config = {
        "uri": os.getenv("NEO4J_URI"),
        "user": os.getenv("NEO4J_USER"),
        "password": os.getenv("NEO4J_PASSWORD"),
        "database": os.getenv("NEO4J_DATABASE"),
    }

    if not all(config.values()):

        raise ValueError(
            "Missing Neo4j configuration. "
            "Check the .env file."
        )

    return config


# ==========================================
# PERSISTENT DATABASE CONNECTION
# ==========================================

@st.cache_resource(show_spinner=False)
def get_driver(uri, user, password):
    """
    Create and reuse a persistent Neo4j driver.

    The driver maintains a connection pool and is
    shared across dashboard reruns.
    """

    driver = GraphDatabase.driver(
        uri,
        auth=(user, password),
    )

    try:

        driver.verify_connectivity()

    except Exception:

        driver.close()

        raise

    # Close the driver when the application exits.
    atexit.register(driver.close)

    print(
        "[Neo4j] Persistent database driver initialized.",
        flush=True,
    )

    return driver


# ==========================================
# CACHED ANALYTICAL QUERY EXECUTION
# ==========================================

@st.cache_data(
    ttl=300,
    max_entries=256,
    show_spinner=False,
)
def execute_cached_query(query, parameters, config):
    """
    Execute a read-only analytical query and cache
    its result for five minutes.

    Each unique query, parameter combination, and
    database configuration receives a separate
    cache entry.
    """

    started = perf_counter()

    driver = get_driver(
        config["uri"],
        config["user"],
        config["password"],
    )

    records, _, keys = driver.execute_query(
        query,
        parameters_=parameters,
        database_=config["database"],
        routing_="r",
    )

    result = pd.DataFrame(
        [record.data() for record in records],
        columns=keys,
    )

    elapsed = perf_counter() - started

    # Log actual database execution time.
    # Cached results do not execute this section.
    print(
        f"[Neo4j] Query executed | "
        f"Rows: {len(result):,} | "
        f"Time: {elapsed:.3f}s",
        flush=True,
    )

    return result


# ==========================================
# PUBLIC QUERY INTERFACE
# ==========================================

def run_query(query, parameters=None):
    """
    Execute an analytical query and return a DataFrame.

    Maintains compatibility with the existing
    dashboard query module.
    """

    config = get_config()

    return execute_cached_query(
        query,
        parameters or {},
        config,
    )


# ==========================================
# CACHE MANAGEMENT
# ==========================================

def clear_query_cache():
    """Clear cached analytical results."""

    execute_cached_query.clear()

    print(
        "[Cache] Analytical query cache cleared.",
        flush=True,
    )
