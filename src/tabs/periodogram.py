import streamlit as st
import matplotlib.pyplot as plt
import numpy as np
import lightkurve as lk
from src.registry import get_objects_by_type, register_object
from src.utils import OBJ_TYPE_LC, OBJ_TYPE_PG
from src.components import render_action_form, render_add_to_collection_block

def render_tab3_periodogram():
    lc_objs = get_objects_by_type(OBJ_TYPE_LC)
    # Remove any FoldedLightCurves from the standard LC selection
    for key in list(lc_objs.keys()):
        if type(lc_objs[key]["object"]).__name__ == "FoldedLightCurve":
            del lc_objs[key]

    if lc_objs:
        st.subheader("Periodogram Spectrum Analysis")
        selected_lc_pg = st.selectbox("Select Light Curve for Analysis", options=list(lc_objs.keys()), format_func=lambda k: k, key="sel_lc_tab3")
        input_lc = lc_objs[selected_lc_pg]["object"]
        
        has_nans = False
        if hasattr(input_lc, 'flux'):
            try:
                has_nans = np.isnan(input_lc.flux.value if hasattr(input_lc.flux, 'value') else input_lc.flux).any()
            except:
                pass
        if has_nans:
            st.warning("⚠️ Light curve contains NaNs. The periodogram calculation will fail or omit data. Please clean it in Tab 2 or check 'Auto-remove NaNs' below.")

        col1, col2 = st.columns([1, 2])
        with col1:
            method = st.selectbox("Method", ["bls", "lombscargle"], format_func=lambda x: "Box Least Squares (BLS)" if x == "bls" else "Lomb-Scargle", key="pg_meth")
            min_period = st.number_input("Minimum Period (days)", value=0.5, min_value=0.01, key="pg_minp")
            max_period = st.number_input("Maximum Period (days)", value=20.0, min_value=0.1, key="pg_maxp")
            auto_rm_nans = st.checkbox("Auto-remove NaNs before calculation", value=has_nans, key="pg_nans_chk")
            
            st.markdown("---")
            st.write("**Periodogram Actions**")
            
            def on_compute_pg(pg_obj_id):
                with st.spinner("Calculating periodogram..."):
                    period_grid = np.arange(min_period, max_period, 0.001)
                    work_lc = input_lc.remove_nans() if auto_rm_nans else input_lc
                    
                    try:
                        pg = work_lc.to_periodogram(method=method, period=period_grid)
                    except Exception as e:
                        return False, f"Periodogram calculation failed: {e}"
                        
                    st.session_state.best_period = float(pg.period_at_max_power.value)
                    if method == "bls":
                        st.session_state.best_t0 = float(pg.transit_time_at_max_power.value)
                    else:
                        st.session_state.best_t0 = float(work_lc.time.value[0])
                        
                    methods = []
                    if auto_rm_nans:
                        methods.append(("remove_nans", {}))
                    methods.append(("to_periodogram", {"method": method, "period": f"np.arange({min_period}, {max_period}, 0.001)"}))
                        
                    call_info = {
                        "parent_ids": [selected_lc_pg],
                        "methods": methods
                    }
                    register_object(pg_obj_id, pg, f"{method.upper()} Periodogram from {selected_lc_pg}", parents=[selected_lc_pg], operation="Periodogram Analysis", call_info=call_info)
                    st.session_state[f"pg_active_{selected_lc_pg}"] = pg_obj_id
                    st.session_state["selected_pg_view"] = pg_obj_id
                    return True, f"Created periodogram '{pg_obj_id}'"
                    
            render_action_form("Compute", f"pg_{method}_{selected_lc_pg}", "pg_comp", on_compute_pg)
                
        with col2:
            pg_objs = get_objects_by_type(OBJ_TYPE_PG)
            active_pg = None
            if pg_objs:
                pg_keys = list(pg_objs.keys())
                default_idx = len(pg_keys) - 1
                if "selected_pg_view" in st.session_state and st.session_state.selected_pg_view in pg_keys:
                    default_idx = pg_keys.index(st.session_state.selected_pg_view)

                active_pg_id = st.selectbox(
                    "Select Periodogram to View", 
                    options=pg_keys, 
                    index=default_idx, 
                    format_func=lambda k: k, 
                    key="pg_view_sel"
                )
                st.session_state.selected_pg_view = active_pg_id
                active_pg = pg_objs[active_pg_id]["object"]

            if active_pg is not None:
                fig, ax = plt.subplots(figsize=(9, 4))
                active_pg.plot(ax=ax)
                st.pyplot(fig)
                plt.close(fig)
                
                pg_period = float(active_pg.period_at_max_power.value) if hasattr(active_pg, "period_at_max_power") else None
                pg_t0 = float(active_pg.transit_time_at_max_power.value) if hasattr(active_pg, "transit_time_at_max_power") and active_pg.transit_time_at_max_power is not None else None
                
                if pg_period is not None:
                    st.success(f"**Highest Power Period ({active_pg_id}):** {pg_period:.6f} days")
                if pg_t0 is not None:
                    st.info(f"**Reference Epoch (t0):** {pg_t0:.6f}")
                
                render_add_to_collection_block(active_pg_id, "add_pg")
            else:
                st.info("Set frequency parameters and click 'Compute Periodogram' to calculate power spectrum.")
    else:
        st.info("No Light Curves in memory. Download or stitch a Light Curve first.")