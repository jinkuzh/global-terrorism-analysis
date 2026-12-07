"""Shared visual styling for GTD Analytics."""

import streamlit as st

COLORS = {
    "background": "#0B1120",
    "surface": "#151F32",
    "border": "#29364D",
    "primary": "#60A5FA",
    "secondary": "#94A3B8",
    "text": "#F1F5F9",
    "success": "#34D399",
    "warning": "#FBBF24",
    "danger": "#F87171",
}

CHART_COLORS = [
    "#60A5FA", "#2DD4BF", "#818CF8",
    "#FBBF24", "#A78BFA", "#94A3B8",
]


def apply_styles():
    """Apply the shared dark dashboard theme and navigation styling."""
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #0B1120;
            color: #F1F5F9;
        }
        [data-testid="stHeader"] {
            background-color: #0B1120;
        }
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
            max-width: 1600px;
        }
        [data-testid="stSidebar"] {
            background-color: #101827;
            border-right: 1px solid #29364D;
        }
        h1, h2, h3 {
            color: #F1F5F9;
            font-weight: 600;
            letter-spacing: -0.5px;
        }
        .gtd-brand {
            padding: 0.3rem 0 0.5rem;
        }
        .gtd-brand-title {
            font-size: 2.05rem;
            font-weight: 800;
            color: #F8FAFC;
            letter-spacing: -1.2px;
            line-height: 1.15;
        }
        .gtd-brand-subtitle {
            font-size: 0.84rem;
            line-height: 1.5;
            color: #94A3B8;
            margin-top: 0.55rem;
        }
        .gtd-section-label {
            color: #94A3B8;
            font-size: 0.73rem;
            font-weight: 700;
            letter-spacing: 0.10em;
            text-transform: uppercase;
            margin: 0.1rem 0 0.4rem;
        }
        [data-testid="stMetric"] {
            background-color: #151F32;
            border: 1px solid #29364D;
            border-radius: 12px;
            padding: 20px;
            min-height: 115px;
        }
        [data-testid="stMetricLabel"] { color: #94A3B8; }
        [data-testid="stMetricValue"] {
            color: #F1F5F9;
            font-weight: 700;
        }
        .stButton > button,
        .stDownloadButton > button {
            border-radius: 8px;
            border: 1px solid #334155;
            background-color: #1E293B;
            color: #F1F5F9;
            font-weight: 500;
        }
        .stButton > button:hover,
        .stDownloadButton > button:hover {
            border-color: #60A5FA;
            color: #60A5FA;
        }
        /* Only the analysis navigation uses flat text-style buttons. */
        .st-key-analysis_navigation .stButton > button {
            background: transparent;
            border: 1px solid transparent;
            border-radius: 7px;
            color: #CBD5E1;
            padding: 0.5rem 0.75rem;
            min-height: 2.3rem;
            justify-content: flex-start;
            box-shadow: none;
        }
        .st-key-analysis_navigation .stButton > button > div {
            width: 100%;
            text-align: left;
        }
        .st-key-analysis_navigation .stButton > button p {
            text-align: left;
            font-size: 0.9rem;
            font-weight: 500;
            margin: 0;
        }
        .st-key-analysis_navigation .stButton > button:hover {
            background: #1C2B40;
            border-color: transparent;
            color: #93C5FD;
        }
        .st-key-analysis_navigation .stButton > button[kind="primary"],
        .st-key-analysis_navigation .stButton > button[data-testid="stBaseButton-primary"] {
            background: #253C55;
            border-color: #34516E;
            color: #93C5FD;
        }
        .st-key-analysis_navigation .stButton > button:focus-visible {
            outline: 2px solid #60A5FA;
            outline-offset: 2px;
        }
        [data-testid="stSidebar"] [data-testid="stTextInput"] input {
            color: #F1F5F9;
            background: #151F32;
        }
        [data-testid="stSidebar"] [data-baseweb="input"],
        [data-testid="stSidebar"] [data-baseweb="select"] > div {
            background-color: #151F32;
            border-color: #334155;
            color: #F1F5F9;
        }
        .stTabs [data-baseweb="tab-list"] { gap: 16px; }
        hr { border-color: #29364D; }
        [data-testid="stDataFrame"] {
            border: 1px solid #29364D;
            border-radius: 10px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(title, description):
    """Render a consistent page heading."""
    st.title(title)
    st.caption(description)
    st.divider()


def section_header(title, description=None):
    """Render a section heading."""
    st.subheader(title)
    if description:
        st.caption(description)


def dashboard_footer():
    """Display source and technology information."""
    st.divider()
    st.caption(
        "Source: Global Terrorism Database (1970–2017) | "
        "Neo4j · Streamlit · Plotly"
    )
    st.caption("For historical research and educational analysis.")
