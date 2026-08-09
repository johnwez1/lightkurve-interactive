import streamlit as st
import matplotlib.pyplot as plt
import numpy as np
import lightkurve as lk
from src.registry import get_objects_by_type, register_object
from src.utils import OBJ_TYPE_LC, OBJ_TYPE_PG
from src.components import render_action_form, render_add_to_collection_block

def render_tab4_folding():
    lc_objs = get_objects_by_type(OBJ_TYPE_LC)
    # Remove any FoldedLightCurves from the standard LC selection
    # to prevent trying to fold an already folded object or cause recursive bugs
    for key in list(lc_objs.keys()):
        if type(lc_objs[key]["object"]).__name__ == "FoldedLightCurve":
            del lc_objs[key]

    if not lc_objs:
        st.info("No Light Curves in memory. Search and download data in Step 0 or extract a light curve in Tab 1.")
        return

    st.subheader("Phase Folding & Diagnostics")
    selected_lc_fold = st.selectbox("Select Light Curve to Fold", options=list(lc_objs.keys()), format_func=lambda k: k, key="sel_lc_tab4")
    input_lc = lc_objs[selected_lc_fold]["object"]
    
    has_nans = False
    if hasattr(input_lc, 'flux'):
        try:
            has_nans = np.isnan(input_lc.flux.value if hasattr(input_lc.flux, 'value') else input_lc.flux).any()
        except:
            pass
    if has_nans:
        st.warning("⚠️ Light curve contains NaNs, which may affect phase folding plots. Enable Auto-remove NaNs or clean it in Tab 2.")

    if len(input_lc) == 0:
        st.warning("Selected light curve contains 0 valid data points for phase folding.")
        return
        
    col1, col2 = st.columns([1, 2])
    with col1:
        pg_objs = get_objects_by_type(OBJ_TYPE_PG)
        if pg_objs:
            with st.expander("Reference Periodograms in Memory", expanded=True):
                selected_pg_inspect = st.selectbox(
                    "Select Periodogram to View Values", 
                    options=list(pg_objs.keys()), 
                    key="tab4_pg_inspect"
                )
                pg_obj = pg_objs[selected_pg_inspect]["object"]
                pg_p = float(pg_obj.period_at_max_power.value) if hasattr(pg_obj, "period_at_max_power") else None
                pg_t0 = float(pg_obj.transit_time_at_max_power.value) if hasattr(pg_obj, "transit_time_at_max_power") and pg_obj.transit_time_at_max_power is not None else None
                
                if pg_p is not None:
                    st.write(f"• **Peak Power Period:** `{pg_p:.6f}` days")
                if pg_t0 is not None:
                    st.write(f"• **Reference Epoch (t0):** `{pg_t0:.6f}`")

        p_default = float(st.session_state.best_period) if st.session_state.best_period else 1.0
        t0_default = float(st.session_state.best_t0) if st.session_state.best_t0 else float(input_lc.time.value[0])
        
        period = st.number_input("Period (days)", value=p_default, format="%.6f", key="fold_p")
        epoch = st.number_input("Reference Epoch (t0)", value=t0_default, format="%.6f", key="fold_t0")
        binsize = st.slider("Phase Bin Size", min_value=0.001, max_value=0.050, value=0.005, format="%.3f", key="fold_bin")
        auto_rm_nans = st.checkbox("Auto-remove NaNs before folding", value=has_nans, key="fold_nans_chk")
        
        display_plot = st.radio("Visualization Mode", ["Folded Light Curve", "River Plot", "Centroid Shifts"], key="fold_mode")
        
        st.markdown("---")
        st.write("**Folding Actions**")
        
        def on_fold(folded_obj_id):
            work_lc = input_lc.remove_nans() if auto_rm_nans else input_lc
            folded_lc = work_lc.fold(period=period, epoch_time=epoch)
            
            methods = []
            if auto_rm_nans:
                methods.append(("remove_nans", {}))
            methods.append(("fold", {"period": round(float(period), 6), "epoch_time": round(float(epoch), 6)}))
            
            call_info = {
                "parent_ids": [selected_lc_fold],
                "methods": methods
            }
            register_object(folded_obj_id, folded_lc, f"Folded (P={period:.4f}d) from {selected_lc_fold}", parents=[selected_lc_fold], operation="Phase Folding", call_info=call_info)
            st.session_state[f"fold_active_{selected_lc_fold}"] = folded_obj_id
            return True, f"Phase folded '{folded_obj_id}'"
            
        render_action_form("Fold", f"folded_p{period:.4f}_{selected_lc_fold}", "fold_btn", on_fold)
            
    with col2:
        if f"fold_active_{selected_lc_fold}" in st.session_state and st.session_state[f"fold_active_{selected_lc_fold}"] in st.session_state.registry:
            folded_lc = st.session_state.registry[st.session_state[f"fold_active_{selected_lc_fold}"]]["object"]
            work_lc = input_lc.remove_nans() if auto_rm_nans else input_lc
            
            if display_plot == "Folded Light Curve":
                binned_lc = folded_lc.bin(time_bin_size=binsize)
                fig, ax = plt.subplots(figsize=(9, 4.5))
                folded_lc.plot(ax=ax, color='gray', alpha=0.3, label="Folded Cadences", linestyle='none', marker='.')
                binned_lc.plot(ax=ax, color='red', marker='o', markersize=4, linestyle='none', label="Binned Phase")
                st.pyplot(fig)
                plt.close(fig)
                
            elif display_plot == "River Plot":
                fig, ax = plt.subplots(figsize=(9, 4.5))
                try:
                    work_lc.plot_river(period=period, epoch_time=epoch, ax=ax)
                    st.pyplot(fig)
                except Exception as e:
                    st.warning(f"Unable to render river plot: {e}")
                plt.close(fig)
                
            elif display_plot == "Centroid Shifts":
                if 'centroid_col' in work_lc.colnames and 'centroid_row' in work_lc.colnames:
                    c_col = work_lc.centroid_col.value if hasattr(work_lc.centroid_col, 'value') else work_lc.centroid_col
                    c_row = work_lc.centroid_row.value if hasattr(work_lc.centroid_row, 'value') else work_lc.centroid_row
                    fig, ax = plt.subplots(figsize=(9, 4.5))
                    col_shift = c_col - np.nanmean(c_col)
                    row_shift = c_row - np.nanmean(c_row)
                    ax.plot(work_lc.time.value, col_shift, label="Column Shift", color="blue", alpha=0.7)
                    ax.plot(work_lc.time.value, row_shift, label="Row Shift", color="orange", alpha=0.7)
                    ax.set_xlabel("Time")
                    ax.set_ylabel("Centroid Shift (Pixels)")
                    ax.legend()
                    st.pyplot(fig)
                    plt.close(fig)
                else:
                    st.warning("Centroid position columns ('centroid_col' / 'centroid_row') are not present in this light curve.")
            
            render_add_to_collection_block(st.session_state[f"fold_active_{selected_lc_fold}"], "add_fold")
        else:
            st.info("Set folding parameters and click 'Fold Light Curve' to calculate phase folded diagnostics.")