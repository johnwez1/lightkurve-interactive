import streamlit as st
from src.sidebar import render_sidebar
from src.tabs import (
    render_tab0_search_results,
    render_tab1_tpf,
    render_tab2_cleaning,
    render_tab3_periodogram,
    render_tab4_folding,
    render_tab5_collections,
)

# --- 1. GLOBAL SETUP & PAGE HEADER ---
st.set_page_config(page_title="Lightkurve Interactive", layout="wide")

# CSS: header title, frosted sticky tab bar, comfortable tab buttons
# NOTE: no palette overrides here - the native theme switch controls all colors.
st.markdown(
    """
    <style>
        /* Inject title into Streamlit native top header bar */
        header[data-testid="stHeader"] {
            display: flex !important;
            align-items: center !important;
            padding-left: 3.5rem !important;
        }

        header[data-testid="stHeader"]::before {
            content: "Lightkurve Interactive";
            font-weight: 700;
            font-size: 1.15rem;
            color: var(--text-color, inherit);
            margin-right: auto !important;
            white-space: nowrap;
        }

        /* 1. Unclip container overflow so position: sticky works across wrappers */
        .main .block-container,
        [data-testid="stMainBlockContainer"],
        [data-testid="stElementContainer"],
        div[data-testid="stElementContainer"],
        [data-testid="stTabs"],
        div[data-testid="stTabs"] {
            overflow: visible !important;
        }

        /* 2. Top padding for main block container */
        .main .block-container,
        [data-testid="stMainBlockContainer"] {
            padding-top: 1.5rem !important;
        }

        /* 3. Frosted sticky tab bar - transparent + blur, adapts to Light/Dark natively */
        div[data-testid="stTabs"] > div:first-child,
        div[data-testid="stTabs"] [data-baseweb="tab-list"],
        div[data-testid="stTabs"] [role="tablist"] {
            position: sticky !important;
            top: 2.875rem !important;
            z-index: 99999 !important;
            background: transparent !important;
            backdrop-filter: blur(10px) !important;
            -webkit-backdrop-filter: blur(10px) !important;
            padding-top: 0.4rem !important;
            padding-bottom: 0.4rem !important;
            border-bottom: 1px solid rgba(128, 128, 128, 0.25) !important;
            gap: 0.75rem !important;
        }

        /* 4. Tab buttons - comfortable size, native theme colors */
        div[data-testid="stTabs"] button[role="tab"] {
            padding-left: 1.25rem !important;
            padding-right: 1.25rem !important;
            font-size: 1.1rem !important;
            font-weight: 600 !important;
            height: 2.75rem !important;
        }

        /* Active selected tab accent */
        div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
            color: var(--primary-color, #ff4b4b) !important;
        }
    </style>
    """,
    unsafe_allow_html=True
)

# Initialize Session State Registries
if "registry" not in st.session_state:
    st.session_state.registry = {}

if "collections" not in st.session_state:
    st.session_state.collections = {}

if "best_period" not in st.session_state:
    st.session_state.best_period = None

if "best_t0" not in st.session_state:
    st.session_state.best_t0 = None

# --- 2. SIDEBAR PANELS ---
render_sidebar()

# --- 3. MAIN WORKSPACE TABS ---
tab_titles = [
    "0. Search Results",
    "1. TPF",
    "2. Light Curve",
    "3. Periodogram",
    "4. Phase Folding",
    "5. Plot Collections",
]

tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs(tab_titles)

with tab0:
    render_tab0_search_results()

with tab1:
    render_tab1_tpf()

with tab2:
    render_tab2_cleaning()

with tab3:
    render_tab3_periodogram()

with tab4:
    render_tab4_folding()

with tab5:
    render_tab5_collections()