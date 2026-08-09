import streamlit as st
import matplotlib.pyplot as plt
import lightkurve as lk
from src.registry import get_objects_by_type, register_object
from src.utils import OBJ_TYPE_TPF, OBJ_TYPE_TPFC
from src.components import render_action_form, render_add_to_collection_block

def render_tab1_tpf():
    tpf_objs = get_objects_by_type(OBJ_TYPE_TPF)
    tpfc_objs = get_objects_by_type(OBJ_TYPE_TPFC)
    
    if not tpf_objs and not tpfc_objs:
        st.info("No Target Pixel Files or TPF Collections in memory. Search and download TPF data in Step 0.")
        return

    st.subheader("Target Pixel File Inspector")
    mode = st.radio("Selection Type", ["Single Target Pixel File", "Target Pixel File Collection"], horizontal=True, key="tpf_mode_rad")

    if mode == "Single Target Pixel File":
        if not tpf_objs:
            st.info("No single TPF objects in memory. Select 'Target Pixel File Collection' or download a single TPF.")
            return
        selected_tpf_id = st.selectbox("Select Target Pixel File", options=list(tpf_objs.keys()), format_func=lambda k: k)
        tpf = tpf_objs[selected_tpf_id]["object"]
        
        if hasattr(tpf, 'flux') and len(tpf.flux.shape) == 3:
            ny, nx = tpf.flux.shape[1], tpf.flux.shape[2]
            st.caption(f"Cutout Dimensions: {nx} x {ny} pixels ({len(tpf)} cadences)")
            
        col1, col2 = st.columns([1, 2])
        with col1:
            mask_type_opts = ["Threshold Mask"]
            if hasattr(tpf, 'pipeline_mask') and tpf.pipeline_mask is not None:
                mask_type_opts.append("Pipeline Mask")
            mask_type = st.radio("Aperture Selection", mask_type_opts, key="tpf_mask_type")
            
            if mask_type == "Threshold Mask":
                threshold = st.slider("Aperture Threshold (Sigma)", min_value=1.0, max_value=15.0, value=3.0, step=0.5)
                target_mask = tpf.create_threshold_mask(threshold=threshold)
            else:
                target_mask = tpf.pipeline_mask
                
            subtract_bkg = st.checkbox("Subtract Background Photometry", value=True, key="tpf_bkg")
            st.write(f"Target Aperture Pixels: **{target_mask.sum()}**")
            if target_mask.sum() == 0:
                st.warning("Aperture threshold produced 0 pixels. Lower the threshold value.")

            frame_idx = st.slider("Inspect Cadence Frame", min_value=0, max_value=max(0, len(tpf)-1), value=0, key="tpf_frame")

            st.markdown("---")
            st.write("**Aperture Light Curve Extraction**")

            def on_extract(new_obj_id):
                raw_lc = tpf.to_lightcurve(aperture_mask=target_mask)
                if subtract_bkg:
                    bkg_mask = ~target_mask
                    if bkg_mask.sum() > 0:
                        bkg_lc = tpf.to_lightcurve(aperture_mask=bkg_mask)
                        bkg_per_pixel = bkg_lc.flux / bkg_mask.sum()
                        bkg_total = bkg_per_pixel * target_mask.sum()
                        extracted_lc = raw_lc.copy()
                        extracted_lc['flux'] = raw_lc.flux - bkg_total
                    else:
                        extracted_lc = raw_lc
                else:
                    extracted_lc = raw_lc
                
                mask_str = f"{selected_tpf_id}.create_threshold_mask(threshold={threshold})" if mask_type == "Threshold Mask" else f"{selected_tpf_id}.pipeline_mask"
                call_info = {
                    "parent_ids": [selected_tpf_id],
                    "method_name": "to_lightcurve",
                    "kwargs": {"aperture_mask": mask_str}
                }
                register_object(new_obj_id, extracted_lc, f"Extracted LC from {selected_tpf_id}", parents=[selected_tpf_id], operation="Aperture Extraction", call_info=call_info)
                return True, f"Created '{new_obj_id}'"
                
            render_action_form("Extract", f"lc_extracted_{selected_tpf_id}", "tpf_ext", on_extract, disabled=(target_mask.sum() == 0))
                
        with col2:
            fig, ax = plt.subplots(figsize=(6, 5))
            tpf.plot(ax=ax, frame=frame_idx, aperture_mask=target_mask, mask_color='red')
            st.pyplot(fig)
            plt.close(fig)
            render_add_to_collection_block(selected_tpf_id, "add_tpf")

    else: 
        if not tpfc_objs:
            st.info("No TPF Collections in memory. Search and download a collection in Step 0.")
            return
        selected_tpfc_id = st.selectbox("Select Target Pixel File Collection", options=list(tpfc_objs.keys()), format_func=lambda k: k)
        tpfc = tpfc_objs[selected_tpfc_id]["object"]
        
        st.write(f"Collection contains **{len(tpfc)}** Target Pixel Files.")
        item_labels = [f"Item {i}: {tpf.meta.get('MISSION', 'TPF')} (Sector/Quarter {tpf.meta.get('SECTOR', tpf.meta.get('QUARTER', 'N/A'))})" for i, tpf in enumerate(tpfc)]
        
        sub_idx = st.selectbox("Inspect Individual TPF Item in Collection", options=list(range(len(tpfc))), format_func=lambda i: item_labels[i])
        selected_sub_tpf = tpfc[sub_idx]

        col1, col2 = st.columns([1, 2])
        with col1:
            threshold = st.slider("Aperture Threshold (Sigma)", min_value=1.0, max_value=15.0, value=3.0, step=0.5, key="tpfc_sig")
            target_mask = selected_sub_tpf.create_threshold_mask(threshold=threshold)

            st.markdown("---")
            st.write("**Batch Collection Operations**")
            
            def on_batch_extract(lcc_id):
                with st.spinner("Extracting light curves across collection..."):
                    lcs = [tpf.to_lightcurve(aperture_mask=tpf.create_threshold_mask(threshold=threshold)) for tpf in tpfc]
                    lcc = lk.LightCurveCollection(lcs)
                    call_info = {
                        "parent_ids": [selected_tpfc_id],
                        "method_name": "to_lightcurve",
                        "kwargs": {"aperture_mask": f"item.create_threshold_mask(threshold={threshold})"},
                        "is_batch": True
                    }
                    register_object(lcc_id, lcc, f"LCC extracted from {selected_tpfc_id}", parents=[selected_tpfc_id], operation="Collection Aperture Extraction", call_info=call_info)
                    return True, f"Created collection '{lcc_id}'"
                    
            render_action_form("Batch Extract", f"lcc_extracted_{selected_tpfc_id}", "tpfc_ext", on_batch_extract)
            
        with col2:
            fig, ax = plt.subplots(figsize=(6, 5))
            selected_sub_tpf.plot(ax=ax, frame=0, aperture_mask=target_mask, mask_color='red')
            ax.set_title(item_labels[sub_idx])
            st.pyplot(fig)
            plt.close(fig)
            render_add_to_collection_block(selected_tpfc_id, "add_tpfc")