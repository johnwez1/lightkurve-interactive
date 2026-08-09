import streamlit as st
import matplotlib.pyplot as plt
import numpy as np
import lightkurve as lk
from src.registry import get_objects_by_type, register_object
from src.utils import OBJ_TYPE_LC, OBJ_TYPE_LCC
from src.components import render_action_form, render_add_to_collection_block

def render_tab2_cleaning():
    lc_objs = get_objects_by_type(OBJ_TYPE_LC)
    # Exclude FoldedLightCurves from general cleaning
    for key in list(lc_objs.keys()):
        if type(lc_objs[key]["object"]).__name__ == "FoldedLightCurve":
            del lc_objs[key]
            
    lcc_objs = get_objects_by_type(OBJ_TYPE_LCC)

    if not lc_objs and not lcc_objs:
        st.info("No Light Curves or Light Curve Collections in memory. Download or extract data in Step 0 / Tab 1.")
        return

    st.subheader("Light Curve Systematics & Cleaning Pipeline")
    mode = st.radio("Selection Type", ["Single Light Curve", "Light Curve Collection"], horizontal=True, key="lc_mode_rad")

    if mode == "Single Light Curve":
        if not lc_objs:
            st.info("No single Light Curves in memory. Select 'Light Curve Collection' or stitch a collection.")
            return
        selected_lc_id = st.selectbox("Select Light Curve", options=list(lc_objs.keys()), format_func=lambda k: k, key="sel_lc_tab2")
        input_lc = lc_objs[selected_lc_id]["object"]
        
        col1, col2 = st.columns([1, 2])
        with col1:
            remove_nans = st.checkbox("Remove NaNs", value=True, key="c_nans")
            remove_outliers = st.checkbox("Remove Outliers (Sigma Clipping)", value=True, key="c_out")
            outlier_sigma = st.slider("Outlier Sigma Threshold", 2.0, 10.0, 5.0, key="c_sig") if remove_outliers else 5.0
            
            use_binning = st.checkbox("Bin Time Series Data", value=False, key="c_bin_chk")
            if use_binning:
                time_bin_size = st.number_input("Time Bin Size (days)", min_value=0.001, max_value=5.0, value=0.1, step=0.01, format="%.3f", key="c_binsize")

            detrend_method = st.radio("Detrending / Scaling Method", ["Flatten (Remove Stellar Trend)", "Normalize Only", "None (Keep Raw Scale)"], key="c_meth")
            if detrend_method == "Flatten (Remove Stellar Trend)":
                max_w = max(11, min(501, len(input_lc)))
                if max_w % 2 == 0:
                    max_w -= 1
                window_len = st.slider("Flattening Window Length (Cadences)", 11, max_w, min(101, max_w), step=2, key="c_win")
                use_transit_mask = st.checkbox("Protect Known Transits During Flattening", value=False, key="c_mask_chk")
                if use_transit_mask:
                    has_nans = False
                    if hasattr(input_lc, 'flux'):
                        try:
                            has_nans = np.isnan(input_lc.flux.value if hasattr(input_lc.flux, 'value') else input_lc.flux).any()
                        except:
                            pass
                    clean_ref_lc = input_lc.remove_nans() if has_nans else input_lc
                    t0_default = float(st.session_state.best_t0) if st.session_state.best_t0 else float(clean_ref_lc.time.value[0])
                    p_mask = st.number_input("Mask Period (days)", value=float(st.session_state.best_period) if st.session_state.best_period else 1.0, format="%.5f", key="c_pmask")
                    t0_mask = st.number_input("Mask Epoch (t0)", value=t0_default, format="%.5f", key="c_t0mask")
                    dur_mask = st.number_input("Transit Duration (days)", value=0.1, step=0.01, key="c_durmask")

            st.markdown("---")
            st.write("**Run Cleaning Pipeline**")
            
            def on_clean(clean_obj_id):
                lc = input_lc.copy()
                methods = []
                if remove_nans:
                    lc = lc.remove_nans()
                    methods.append(("remove_nans", {}))
                if remove_outliers:
                    lc = lc.remove_outliers(sigma=outlier_sigma)
                    methods.append(("remove_outliers", {"sigma": outlier_sigma}))

                if use_binning:
                    lc = lc.bin(time_bin_size=time_bin_size)
                    methods.append(("bin", {"time_bin_size": round(float(time_bin_size), 3)}))
                    
                if detrend_method == "Flatten (Remove Stellar Trend)":
                    if use_transit_mask:
                        t_mask = lc.create_transit_mask(period=p_mask, transit_time=t0_mask, duration=dur_mask)
                        lc = lc.flatten(window_length=window_len, mask=t_mask)
                        mask_expr = f"{selected_lc_id}.create_transit_mask(period={round(float(p_mask), 5)}, transit_time={round(float(t0_mask), 5)}, duration={round(float(dur_mask), 3)})"
                        methods.append(("flatten", {"window_length": window_len, "mask": mask_expr}))
                    else:
                        lc = lc.flatten(window_length=window_len)
                        methods.append(("flatten", {"window_length": window_len}))
                elif detrend_method == "Normalize Only":
                    lc = lc.normalize()
                    methods.append(("normalize", {}))
                
                call_info = {"parent_ids": [selected_lc_id], "methods": methods}
                register_object(clean_obj_id, lc, f"Cleaned from {selected_lc_id}", parents=[selected_lc_id], operation="Pre-processing Pipeline", call_info=call_info)
                return True, f"Cleaned '{clean_obj_id}'"
                
            active_lc_id = render_action_form("Apply", f"lc_clean_{selected_lc_id}", "lc_clean", on_clean)
            if active_lc_id not in st.session_state.registry:
                active_lc_id = selected_lc_id
                
        with col2:
            fig, ax = plt.subplots(figsize=(9, 4.5))
            input_lc.plot(ax=ax, label=selected_lc_id, color="black", linewidth=0.8)
            ax.set_title(f"Active Light Curve: {selected_lc_id}")
            st.pyplot(fig)
            plt.close(fig)
            render_add_to_collection_block(active_lc_id, "add_lc")

    else:
        if not lcc_objs:
            st.info("No Light Curve Collections in memory. Download a collection in Step 0 or extract from TPF Collection.")
            return
        selected_lcc_id = st.selectbox("Select Light Curve Collection", options=list(lcc_objs.keys()), format_func=lambda k: k)
        lcc = lcc_objs[selected_lcc_id]["object"]

        st.write(f"Collection contains **{len(lcc)}** Light Curves.")
        item_labels = [f"Item {i}: {lc.meta.get('MISSION', 'LC')} (Sector/Quarter {lc.meta.get('SECTOR', lc.meta.get('QUARTER', 'N/A'))})" for i, lc in enumerate(lcc)]

        col1, col2 = st.columns([1, 2])
        with col1:
            sub_idx = st.selectbox("Inspect Individual Item in Collection", options=list(range(len(lcc))), format_func=lambda i: item_labels[i])
            selected_sub_lc = lcc[sub_idx]

            st.markdown("---")
            st.write("**Stitch Collection Pipeline**")
            stitch_mode = st.selectbox("Stitch Normalization Parameter", ["Normalize Each Curve (Lightkurve Default)", "Keep Raw Flux Units (corrector_func=None)"], key="stitch_norm_mode")
            
            def on_stitch(stitched_id):
                with st.spinner("Stitching light curve collection..."):
                    if stitch_mode == "Normalize Each Curve (Lightkurve Default)":
                        stitched = lcc.stitch()
                        call_info = {"parent_ids": [selected_lcc_id], "method_name": "stitch", "kwargs": {}}
                    else:
                        stitched = lcc.stitch(corrector_func=None)
                        call_info = {"parent_ids": [selected_lcc_id], "method_name": "stitch", "kwargs": {"corrector_func": "None"}}
                    register_object(stitched_id, stitched, f"Stitched LC from {selected_lcc_id}", parents=[selected_lcc_id], operation="Stitch Collection", call_info=call_info)
                    return True, f"Stitched '{stitched_id}'"
                    
            render_action_form("Stitch", f"lc_stitched_{selected_lcc_id}", "lcc_stitch", on_stitch)

            st.markdown("---")
            st.write("**Batch Collection Preprocessing**")
            remove_nans = st.checkbox("Remove NaNs Across Collection", value=True, key="lcc_nans")
            remove_outliers = st.checkbox("Remove Outliers Across Collection", value=True, key="lcc_out")
            outlier_sigma = st.slider("Outlier Sigma", 2.0, 10.0, 5.0, key="lcc_sig") if remove_outliers else 5.0
            use_batch_bin = st.checkbox("Bin Time Series Across Collection", value=False, key="lcc_bin_chk")
            if use_batch_bin:
                batch_time_bin_size = st.number_input("Time Bin Size (days)", min_value=0.001, max_value=5.0, value=0.1, step=0.01, format="%.3f", key="lcc_binsize")
            
            def on_batch_clean(clean_lcc_id):
                with st.spinner("Cleaning collection items..."):
                    cleaned_list = []
                    for item in lcc:
                        c_item = item.copy()
                        if remove_nans:
                            c_item = c_item.remove_nans()
                        if remove_outliers:
                            c_item = c_item.remove_outliers(sigma=outlier_sigma)
                        if use_batch_bin:
                            c_item = c_item.bin(time_bin_size=batch_time_bin_size)
                        cleaned_list.append(c_item)
                    clean_lcc = lk.LightCurveCollection(cleaned_list)
                    methods = []
                    if remove_nans:
                        methods.append(("remove_nans", {}))
                    if remove_outliers:
                        methods.append(("remove_outliers", {"sigma": outlier_sigma}))
                    if use_batch_bin:
                        methods.append(("bin", {"time_bin_size": round(float(batch_time_bin_size), 3)}))
                        
                    call_info = {"parent_ids": [selected_lcc_id], "methods": methods, "is_batch": True}
                    register_object(clean_lcc_id, clean_lcc, f"Cleaned LCC from {selected_lcc_id}", parents=[selected_lcc_id], operation="Collection Preprocessing", call_info=call_info)
                    return True, f"Cleaned collection '{clean_lcc_id}'"
                    
            render_action_form("Batch Clean", f"lcc_clean_{selected_lcc_id}", "lcc_batch", on_batch_clean)
            
        with col2:
            plot_view = st.radio("Plot View Mode", ["Selected Item", "All Collection Items Overlaid"], horizontal=True, key=f"lcc_pview_{selected_lcc_id}")
            fig, ax = plt.subplots(figsize=(9, 4.5))
            if plot_view == "Selected Item":
                selected_sub_lc.plot(ax=ax, label=item_labels[sub_idx])
            else:
                lcc.plot(ax=ax)
            st.pyplot(fig)
            plt.close(fig)
            render_add_to_collection_block(selected_lcc_id, "add_lcc")