import streamlit as st
from src.api import search_data, fetch_emac_news_feed, fetch_arxiv_news_feed
from src.registry import register_object

@st.dialog("Pipeline Execution Code", width="large")
def show_pipeline_code_dialog(obj_id: str):
    st.markdown(f"### Chronological Execution Pipeline for `{obj_id}`")
    code_str = st.session_state.registry.get(obj_id, {}).get("full_pipeline_code", "# Object not found")
    st.code(code_str, language="python")

@st.dialog("Confirm Delete")
def confirm_delete_dialog(obj_id: str):
    st.markdown(f"**Delete `{obj_id}`?**")
    st.caption("This will remove the object from memory.")
    col_no, col_yes = st.columns(2)
    with col_no:
        if st.button("Cancel", use_container_width=True, key=f"dlg_cancel_{obj_id}"):
            st.rerun()
    with col_yes:
        if st.button("Confirm Delete", type="primary", use_container_width=True, key=f"dlg_confirm_{obj_id}"):
            del st.session_state.registry[obj_id]
            for meta in st.session_state.registry.values():
                if obj_id in meta.get("children", []):
                    meta["children"].remove(obj_id)
            st.rerun()

def render_sidebar():
    st.sidebar.title("Controls & Feeds")

    if "pending_toast" in st.session_state:
        msg, icon = st.session_state.pending_toast
        del st.session_state.pending_toast
        st.toast(msg, icon=icon)

    if "target_input" not in st.session_state:
        st.session_state.target_input = "10264202"
        
    if "pending_arxiv_target" in st.session_state:
        st.session_state.target_input = st.session_state.pending_arxiv_target
        del st.session_state.pending_arxiv_target
        
    # 1. Archive Search Expander
    # Note: Streamlit's st.expander currently ignores dynamic `expanded` state updates
    # after the very first render cycle due to how it manages internal React component keys.
    # Therefore, we must leave it expanded=True.
    with st.sidebar.expander("Archive Search", expanded=True):
        data_mode = st.radio(
            "Data Mode", 
            ["Pre-processed Light Curve", "Official Target Pixel File", "FFI Cutout (TESScut)"],
            key="sb_data_mode"
        )
        
        target_name = st.text_input("Target Name", key="target_input")

        if data_mode == "FFI Cutout (TESScut)":
            mission = "TESS"
            st.selectbox("Mission", ["TESS"], disabled=True, key="sb_mission_dis")
            seq_options = list(range(1, 91))
            seq_label = "Sector Numbers"
        else:
            mission = st.selectbox("Mission", ["All", "TESS", "Kepler", "K2"], key="sb_mission_sel")
            if mission == "TESS":
                seq_options = list(range(1, 91))
                seq_label = "Sector Numbers"
            elif mission == "Kepler":
                seq_options = list(range(0, 18))
                seq_label = "Quarter Numbers"
            elif mission == "K2":
                seq_options = list(range(0, 21))
                seq_label = "Campaign Numbers"
            else:
                seq_options = list(range(0, 91))
                seq_label = "Observation Sequences"

        # Observation Sequence Multi-select with All Toggle
        select_all_seq = st.checkbox(f"Select All {seq_label}", value=False, key="sb_sel_all_seq")
        default_seqs = seq_options if select_all_seq else []
        selected_seqs = st.multiselect(
            f"{seq_label}", 
            options=seq_options, 
            default=default_seqs,
            help="Choose sequence numbers, or check 'Select All' to select every sequence and unselect individual numbers as needed.",
            key="sb_seq_multi"
        )

        # Pipeline author choices
        if data_mode == "Pre-processed Light Curve":
            if mission == "TESS":
                author_opts = ["All", "SPOC", "QLP", "TESS-SPOC"]
            elif mission == "Kepler":
                author_opts = ["All", "Kepler"]
            elif mission == "K2":
                author_opts = ["All", "K2", "EVEREST"]
            else:
                author_opts = ["All", "SPOC", "QLP", "Kepler", "K2", "EVEREST", "TESS-SPOC"]
            author = st.selectbox("Author / Pipeline", author_opts, key="sb_author_sel")
        else:
            author = "All"

        if st.button("Search MAST Archives", type="primary", use_container_width=True):
            with st.spinner("Executing MAST Search (Step 0)..."):
                seq_param = selected_seqs if len(selected_seqs) > 0 else None
                try:
                    sr = search_data(target_name, seq_param, mission, author, data_mode)
                except Exception as e:
                    sr = None
                    st.error(f"MAST Search error: {e}")
                
                if sr is not None:
                    clean_name = target_name.replace(" ", "_").replace("-", "_")
                    sr_id = f"sr_{clean_name}"
                    search_func = "search_tesscut" if data_mode == "FFI Cutout (TESScut)" else ("search_targetpixelfile" if data_mode == "Official Target Pixel File" else "search_lightcurve")
                    call_info = {
                        "search_meta": {
                            "search_func": search_func,
                            "search_kwargs": getattr(sr, "search_kwargs", {"target": target_name})
                        }
                    }
                    register_object(sr_id, sr, f"MAST Search for {target_name}", parents=[], operation="MAST Search Query", call_info=call_info, allow_overwrite=True, target_id=target_name)

                    st.session_state.search_result = {
                        "sr": sr,
                        "sr_id": sr_id,
                        "data_mode": data_mode,
                        "target_name": target_name,
                        "mission": mission,
                        "author": author,
                        "quality_bitmask": "default",
                        "selected_seqs": selected_seqs
                    }
                    st.session_state.pending_toast = (f"Found {len(sr)} datasets for '{target_name}'", "✅")
                    st.rerun()
                else:
                    st.session_state.search_result = None
                    st.error("No search results found matching criteria.")

    # 2. arXiv Exoplanet Research & Target Finder Expander
    with st.sidebar.expander("arXiv Exoplanet Papers & Targets", expanded=False):
        papers = fetch_arxiv_news_feed()
        if papers:
            with st.container(height=500, border=False):
                for p_idx, paper in enumerate(papers):
                    st.markdown(f"**[{paper['title']}]({paper['link']})**")
                    if paper['targets']:
                        st.caption("Detected Targets in Abstract:")
                        t_cols = st.columns(min(3, len(paper['targets'])))
                        for idx, t_name in enumerate(paper['targets']):
                            with t_cols[idx % 3]:
                                if st.button(f"Search {t_name}", key=f"arxiv_t_{p_idx}_{t_name}_{idx}"):
                                    st.session_state.pending_arxiv_target = t_name
                                    st.session_state.pending_toast = (f"'{t_name}' added to search", "🔎")
                                    st.rerun()
                    st.markdown("---")
        else:
            st.write("No recent arXiv papers found with target catalog identifiers.")

    # 3. NASA News Expander
    with st.sidebar.expander("EMAC News", expanded=False):
        news_items = fetch_emac_news_feed()
        if news_items:
            with st.container(height=500, border=False):
                for item in news_items:
                    st.markdown(f"**[{item['title']}]({item['link']})**")
                    if item['pubDate']:
                        st.caption(item['pubDate'])
                    st.markdown("---")
        else:
            st.write("Unable to fetch EMAC RSS feed.")

    # 4. Objects & Code Expander (at bottom)
    with st.sidebar.expander("Objects & Code", expanded=False):
        st.markdown(
            """
            <style>
                .red-delete-btn {
                    width: 100%;
                }
                .red-delete-btn button {
                    color: #ff4b4b !important;
                    border-color: #ff4b4b !important;
                    background-color: rgba(255, 75, 75, 0.1) !important;
                }
                .red-delete-btn button:hover {
                    color: #ffffff !important;
                    background-color: #ff4b4b !important;
                    border-color: #ff4b4b !important;
                }
                .red-delete-btn button * {
                    color: inherit !important;
                }
            </style>
            """,
            unsafe_allow_html=True
        )
        if not st.session_state.registry:
            st.caption("No objects in memory. Search & download data to view objects and code.")
        else:
            with st.container(height=500, border=False):
                for obj_id, meta in list(st.session_state.registry.items()):
                    with st.container(border=True):
                        col_title, col_code_btn, col_del_btn = st.columns([0.56, 0.22, 0.22], vertical_alignment="center")
                        with col_title:
                            st.markdown(f"**`{obj_id}`**")
                            st.caption(f"Type: `{meta['type']}`")
                        with col_code_btn:
                            if st.button("", icon=":material/code:", key=f"sb_code_{obj_id}", help=f"View full pipeline code for {obj_id}", use_container_width=True):
                                show_pipeline_code_dialog(obj_id)
                        with col_del_btn:
                            st.markdown('<div class="red-delete-btn">', unsafe_allow_html=True)
                            if st.button("", icon=":material/delete:", key=f"sb_del_{obj_id}", help=f"Delete {obj_id}", use_container_width=True):
                                confirm_delete_dialog(obj_id)
                            st.markdown('</div>', unsafe_allow_html=True)
