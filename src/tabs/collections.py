import streamlit as st
import matplotlib.pyplot as plt
import lightkurve as lk
from src.utils import OBJ_TYPE_TPF, OBJ_TYPE_TPFC

def render_plot_card(oid, selected_cid, figsize):
    with st.container(border=True):
        col_title, col_btn = st.columns([6, 1])
        with col_title:
            otype = st.session_state.registry[oid]["type"]
            st.markdown(f"**{oid}**<br><span style='font-size: 0.8em; color: gray;'>`{otype}`</span>", unsafe_allow_html=True)
        with col_btn:
            if st.button("✕", key=f"rem_{selected_cid}_{oid}", help="Remove from collection"):
                st.session_state.collections[selected_cid]["stubs"].remove(oid)
                st.rerun()
        
        obj = st.session_state.registry[oid]["object"]
        
        fig, ax = plt.subplots(figsize=figsize)
        try:
            if isinstance(obj, lk.collections.TargetPixelFileCollection):
                obj[0].plot(ax=ax)
            elif hasattr(obj, 'plot'):
                obj.plot(ax=ax)
        except Exception as e:
            ax.text(0.5, 0.5, f"Plot error: {e}", ha='center', va='center')
        
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

def render_tab5_collections():
    if not st.session_state.collections:
        st.info("No plot collections created yet. Use 'Add Plot(s) to Collection' under any rendered plot to create one.")
        return

    st.subheader("Dashboard & Plot Collections")
    
    coll_keys = list(st.session_state.collections.keys())
    default_idx = 0
    if "active_cid" in st.session_state and st.session_state.active_cid in coll_keys:
        default_idx = coll_keys.index(st.session_state.active_cid)
        
    selected_cid = st.selectbox(
        "Active Collection",
        options=coll_keys,
        index=default_idx,
        format_func=lambda k: st.session_state.collections[k]["name"],
        key="tab5_coll_sel"
    )
    st.session_state.active_cid = selected_cid
    coll = st.session_state.collections[selected_cid]
    
    # Dashboard Controls
    with st.expander("Dashboard Settings", expanded=True):
        col_layout, col_act = st.columns([4, 1])
        with col_layout:
            grid_cols = st.radio(
                "Grid Layout Columns", 
                [1, 2], 
                horizontal=True, 
                format_func=lambda x: f"{x} Column{'s' if x > 1 else ''}"
            )
        with col_act:
            st.markdown("<div style='margin-top: 1.76rem;'></div>", unsafe_allow_html=True)
            if st.button("Delete Collection", type="primary", use_container_width=True):
                del st.session_state.collections[selected_cid]
                if "active_cid" in st.session_state:
                    del st.session_state.active_cid
                st.rerun()
                
    obj_ids = list(coll["stubs"])
    if not obj_ids:
        st.info("No objects remaining in this collection.")
        return
        
    valid_oids = [oid for oid in obj_ids if oid in st.session_state.registry]
    missing_oids = [oid for oid in obj_ids if oid not in st.session_state.registry]
    
    if missing_oids:
        st.warning(f"⚠️ Some objects were deleted from memory and cannot be rendered: {', '.join(missing_oids)}")

    # Render Grid
    for i in range(0, len(valid_oids), grid_cols):
        cols = st.columns(grid_cols)
        for j in range(grid_cols):
            if i + j < len(valid_oids):
                oid = valid_oids[i + j]
                with cols[j]:
                    otype = st.session_state.registry[oid]["type"]
                    
                    # Dynamically adjust figsize so subplots don't squish axes too hard
                    if grid_cols == 1:
                        figsize = (10, 4) if otype not in [OBJ_TYPE_TPF, OBJ_TYPE_TPFC] else (6, 6)
                    else:
                        figsize = (6, 4) if otype not in [OBJ_TYPE_TPF, OBJ_TYPE_TPFC] else (5, 5)
                        
                    render_plot_card(oid, selected_cid, figsize)