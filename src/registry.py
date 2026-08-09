import streamlit as st
from src.utils import (
    infer_object_type,
    extract_target_id_from_meta,
    compute_code_snippet
)

def register_object(
    obj_id: str, 
    obj, 
    label: str, 
    parents: list[str] | None = None, 
    operation: str = "Created",
    call_info: dict | None = None,
    allow_overwrite: bool = False,
    target_id: str | None = None
) -> bool:
    if parents is None:
        parents = []
        
    if obj_id in st.session_state.registry and not allow_overwrite:
        st.toast(f"'{obj_id}' already exists", icon="⚠️")
        return False
        
    obj_type = infer_object_type(obj)
    if obj_type is None:
        obj_type = type(obj).__name__
    
    if not target_id:
        target_id = extract_target_id_from_meta(obj)
    if not target_id and parents and parents[0] in st.session_state.registry:
        target_id = st.session_state.registry[parents[0]].get("target_id")
    if not target_id:
        target_id = "Unknown Target"

    meta_dict = {
        "object": obj,
        "type": obj_type,
        "label": label,
        "parents": parents,
        "children": [],
        "operation": operation,
        "call_info": call_info or {},
        "target_id": target_id
    }
    
    code_snippet = compute_code_snippet(obj_id, meta_dict)
    
    lines = []
    if parents and parents[0] in st.session_state.registry:
        lines.append(st.session_state.registry[parents[0]].get("full_pipeline_code", ""))
    else:
        lines.extend([
            "# ========================================================",
            f"# Reproducible Lightkurve Pipeline Code",
            "# ========================================================",
            "import lightkurve as lk",
            "import numpy as np",
            "import matplotlib.pyplot as plt",
            ""
        ])
    lines.append(f"# Operation: {operation} -> {obj_id}")
    lines.append(code_snippet)
    lines.append("")
    
    meta_dict["full_pipeline_code"] = "\n".join(lines)
    st.session_state.registry[obj_id] = meta_dict
    
    for pid in parents:
        if pid in st.session_state.registry:
            if obj_id not in st.session_state.registry[pid]["children"]:
                st.session_state.registry[pid]["children"].append(obj_id)

    return True

def get_objects_by_type(obj_type: str):
    return {k: v for k, v in st.session_state.registry.items() if v.get("type") == obj_type}
