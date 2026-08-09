import streamlit as st
import lightkurve as lk
from src.api import download_from_search
from src.registry import register_object
from src.components import render_action_form

def render_tab0_search_results():
    st.subheader("Step 0: MAST Search Results & Data Ingestion")
    
    if "search_result" not in st.session_state or st.session_state.search_result is None:
        st.info("No active MAST search results. Enter search criteria in the sidebar and click 'Search MAST Archives'.")
        return
        
    res_data = st.session_state.search_result
    sr = res_data["sr"]
    clean_target = res_data["target_name"].replace(" ", "_").replace("-", "_")
    sr_id = res_data.get("sr_id", f"sr_{clean_target}")
    target_name = res_data["target_name"]
    data_mode = res_data["data_mode"]
    quality_bitmask = res_data.get("quality_bitmask", "default")
    cutout_size = res_data.get("cutout_size", 15)

    if data_mode == "Pre-processed Light Curve":
        default_obj_name = f"{clean_target}_LCC" if len(sr) > 1 else f"{clean_target}_LC"
    elif data_mode == "Official Target Pixel File":
        default_obj_name = f"{clean_target}_TPFC" if len(sr) > 1 else f"{clean_target}_TPF"
    else: 
        default_obj_name = f"{clean_target}_TESScut"

    st.write(f"Found **{len(sr)}** observation entries for **{target_name}** ({data_mode}).")
    
    df = sr.table.to_pandas()
    display_cols = ['mission', 'target_name', 'author', 'exptime', 'year', 'distance']
    avail_cols = [c for c in display_cols if c in df.columns]
    df_display = df[avail_cols].copy() if avail_cols else df.iloc[:, :6].copy()
    df_display.insert(0, "Row Index", range(len(df_display)))

    st.dataframe(df_display, use_container_width=True, hide_index=True)

    col1, col2 = st.columns([2, 1])
    with col1:
        select_all_rows = st.checkbox("Select All Search Results", value=True, key="sr_sel_all")
        default_selected = list(range(len(sr))) if select_all_rows else []
        selected_rows = st.multiselect(
            "Select Specific Results to Download",
            options=list(range(len(sr))),
            default=default_selected,
            format_func=lambda i: f"Row {i}: {df_display.iloc[i].get('mission', '')} ({df_display.iloc[i].get('author', 'MAST')})"
        )
    with col2:
        st.write("**Download Actions**")
        if data_mode == "FFI Cutout (TESScut)":
            cutout_size = st.slider("Cutout Size (Pixels)", min_value=5, max_value=50, value=15, key="sr_cutout_slider")
        else:
            cutout_size = 15

        def on_download(obj_id):
            if not selected_rows:
                return False, "No search results selected for download."
            with st.spinner(f"Downloading {len(selected_rows)} item(s) from MAST..."):
                dl_obj = download_from_search(sr, selected_rows, quality_bitmask, cutout_size)
                if dl_obj is not None:
                    dl_func = "download_all" if isinstance(dl_obj, (lk.collections.LightCurveCollection, lk.collections.TargetPixelFileCollection)) else "download"
                    dl_kw = {"quality_bitmask": quality_bitmask, "cutout_size": cutout_size} if data_mode == "FFI Cutout (TESScut)" else {"quality_bitmask": quality_bitmask}

                    call_info = {
                        "parent_ids": [sr_id],
                        "method_name": dl_func,
                        "kwargs": dl_kw
                    }
                    register_object(obj_id, dl_obj, f"{obj_id} Download", parents=[sr_id], operation="MAST Download", call_info=call_info)
                    return True, f"Downloaded '{obj_id}'"
                return False, "Failed to download selected datasets."
                
        render_action_form("Download", default_obj_name, "sr", on_download)
