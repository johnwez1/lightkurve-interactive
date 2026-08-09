import streamlit as st

def extract_target_id(obj_id: str) -> str:
    """Extract target identifier directly from registry to ensure consistency."""
    if "registry" in st.session_state and obj_id in st.session_state.registry:
        return st.session_state.registry[obj_id].get("target_id", "Object")
    return obj_id.replace("_", " ")

def add_items_to_plot_collection(obj_ids: list[str], coll_name: str):
    target_coll = coll_name.strip()
    if not target_coll:
        return

    matched_cid = None
    for cid, cdata in st.session_state.collections.items():
        if cdata["name"].strip().lower() == target_coll.lower():
            matched_cid = cid
            break
            
    if matched_cid:
        for oid in obj_ids:
            if oid not in st.session_state.collections[matched_cid]["stubs"]:
                st.session_state.collections[matched_cid]["stubs"].append(oid)
        st.session_state.selected_collection_name = st.session_state.collections[matched_cid]["name"]
        st.session_state.active_cid = matched_cid
    else:
        new_cid = f"coll_{len(st.session_state.collections)+1}"
        st.session_state.collections[new_cid] = {
            "name": target_coll,
            "stubs": list(obj_ids)
        }
        st.session_state.selected_collection_name = target_coll
        st.session_state.active_cid = new_cid

@st.dialog("Add Plot(s) to Collection")
def add_to_collection_dialog(obj_id_list, default_coll_name, key_prefix):
    st.markdown("### Select / Create Plot Collection")
    
    if "pending_success_toast" in st.session_state:
        st.toast(st.session_state.pending_success_toast, icon="✅")
        del st.session_state.pending_success_toast
        
    existing_colls = list(st.session_state.collections.values())
    coll_names = [c["name"] for c in existing_colls]
    
    if coll_names:
        options = coll_names + ["[+ Create New Collection]"]
        chosen_opt = st.selectbox("Choose Plot Collection", options=options, key=f"{key_prefix}_dlg_sel")
        
        if chosen_opt == "[+ Create New Collection]":
            coll_name = st.text_input("Name new plot collection", value=default_coll_name, key=f"{key_prefix}_dlg_txt")
        else:
            coll_name = chosen_opt
    else:
        st.caption("No existing collections. Type a name to create one.")
        coll_name = st.text_input("Name new plot collection", value=default_coll_name, key=f"{key_prefix}_dlg_txt")
        
    final_coll_name = (coll_name or "").strip()
    btn_label = f"Add {len(obj_id_list)} Plot(s) to '{final_coll_name}'" if len(obj_id_list) > 1 else f"Add Plot to '{final_coll_name}'"
    
    if st.button(btn_label, type="primary", use_container_width=True, key=f"{key_prefix}_dlg_btn"):
        if not final_coll_name:
            st.error("Collection name cannot be empty.")
        else:
            add_items_to_plot_collection(obj_id_list, final_coll_name)
            st.session_state.pending_success_toast = f"Added to collection '{final_coll_name}'"
            st.rerun() # This automatically closes the dialog and refreshes the parent page

def render_add_to_collection_block(active_obj_ids: list[str] | str, key_prefix: str):
    st.markdown("---")
    if isinstance(active_obj_ids, str):
        obj_id_list = [active_obj_ids]
    else:
        obj_id_list = [o for o in active_obj_ids if o]

    if not obj_id_list:
        return

    primary_id = obj_id_list[0]
    target_id = extract_target_id(primary_id)
    default_coll_name = f"{target_id} Collection"

    if st.button("➕ Add Plot(s) to Collection", key=f"{key_prefix}_open_dlg_btn"):
        add_to_collection_dialog(obj_id_list, default_coll_name, key_prefix)

def render_action_form(btn_label: str, default_obj_name: str, key_prefix: str, callback_fn, disabled: bool = False):
    if "pending_success_toast" in st.session_state:
        st.toast(st.session_state.pending_success_toast, icon="✅")
        del st.session_state.pending_success_toast

    col_name, col_btn = st.columns([2, 1])
    with col_name:
        # Bake the default name into the widget key. 
        # This forces Streamlit to treat it as a brand new widget and reset its value 
        # whenever the upstream selected object or target changes.
        safe_key = default_obj_name.replace(" ", "_").replace(".", "_")
        widget_key = f"{key_prefix}_{safe_key}_name_input"
        custom_name = st.text_input("New Object Name", value=default_obj_name, key=widget_key)
    with col_btn:
        st.markdown("<div style='margin-top: 1.76rem;'></div>", unsafe_allow_html=True)
        btn_run = st.button(btn_label, type="primary", use_container_width=True, disabled=disabled, key=f"{key_prefix}_{safe_key}_btn")

    if btn_run:
        obj_id = custom_name.replace(" ", "_")
        if obj_id in st.session_state.registry:
            st.warning(f"Object name '{obj_id}' already exists in memory. Please choose a different name.")
        else:
            success, msg = callback_fn(obj_id)
            if success:
                st.session_state.pending_success_toast = msg
                st.rerun()
            elif msg:
                st.error(msg)
    
    return custom_name.replace(" ", "_")
