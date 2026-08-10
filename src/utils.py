import streamlit as st
import lightkurve as lk

# Object Type Constants
OBJ_TYPE_LC = "LightCurve"
OBJ_TYPE_LCC = "LightCurveCollection"
OBJ_TYPE_TPF = "TargetPixelFile"
OBJ_TYPE_TPFC = "TargetPixelFileCollection"
OBJ_TYPE_PG = "Periodogram"
OBJ_TYPE_FOLDED = "FoldedLightCurve"
OBJ_TYPE_SR = "SearchResult"

def format_val(v):
    if isinstance(v, str):
        if v.startswith("np.") or v == "None":
            return v
        if ".create_threshold_mask" in v or ".pipeline_mask" in v or ".create_transit_mask" in v:
            return v
        return f"'{v}'"
    return str(v)

def infer_object_type(obj):
    if isinstance(obj, lk.LightCurve):
        return OBJ_TYPE_LC
    elif isinstance(obj, lk.collections.LightCurveCollection):
        return OBJ_TYPE_LCC
    elif hasattr(lk, "TargetPixelFile") and isinstance(obj, lk.TargetPixelFile):
        return OBJ_TYPE_TPF
    elif hasattr(lk, "KeplerTargetPixelFile") and isinstance(obj, (lk.KeplerTargetPixelFile, lk.TessTargetPixelFile)):
        return OBJ_TYPE_TPF
    elif isinstance(obj, lk.collections.TargetPixelFileCollection):
        return OBJ_TYPE_TPFC
    elif hasattr(obj, "period_at_max_power"):
        return OBJ_TYPE_PG
    
    obj_name = type(obj).__name__
    if "SearchResult" in obj_name:
        return OBJ_TYPE_SR
    elif "Periodogram" in obj_name:
        return OBJ_TYPE_PG
    elif "FoldedLightCurve" in obj_name:
        return OBJ_TYPE_FOLDED
    elif "LightCurveCollection" in obj_name:
        return OBJ_TYPE_LCC
    elif "TargetPixelFileCollection" in obj_name:
        return OBJ_TYPE_TPFC
    elif "LightCurve" in obj_name:
        return OBJ_TYPE_LC
    elif "TargetPixelFile" in obj_name:
        return OBJ_TYPE_TPF
        
    return obj_name

def extract_target_id_from_meta(obj):
    def clean_val(val):
        if not val or str(val).strip().lower() in ["target", "none", "unknown", ""]:
            return None
        return str(val).strip()

    if hasattr(obj, "meta") and obj.meta:
        meta = obj.meta
        for key in ["OBJECT", "LABEL", "TARGETID", "TICID", "KICID"]:
            val = clean_val(meta.get(key) if hasattr(meta, "get") else None)
            if val:
                return val

    for attr in ["label", "targetid"]:
        val = clean_val(getattr(obj, attr, None))
        if val:
            return val
    return None

def compute_code_snippet(obj_id: str, meta: dict) -> str:
    call_info = meta.get("call_info", {})
    if not call_info:
        return f"# {obj_id} = ... ({meta.get('operation', 'Created')})"

    if "custom_code" in call_info:
        return call_info["custom_code"]

    if "search_meta" in call_info:
        sm = call_info["search_meta"]
        s_func = sm["search_func"]
        s_kwargs = ", ".join([f"{k}={format_val(v)}" for k, v in sm["search_kwargs"].items() if v is not None])
        if "download_func" in sm:
            dl_func = sm["download_func"]
            dl_kwargs = ", ".join([f"{k}={format_val(v)}" for k, v in sm["download_kwargs"].items() if v is not None and v != 0])
            dl_str = f".{dl_func}({dl_kwargs})" if dl_kwargs else f".{dl_func}()"
            return f"{obj_id} = lk.{s_func}({s_kwargs}){dl_str}"
        else:
            return f"{obj_id} = lk.{s_func}({s_kwargs})"

    # Case 2: Method Call / Method Chain on Parent Object
    parents = meta.get("parents", [])
    parent_var = parents[0] if parents else "obj"

    methods = call_info.get("methods", [])
    if not methods and "method_name" in call_info:
        methods = [(call_info["method_name"], call_info.get("kwargs", {}))]

    chain_strs = []
    for m_name, m_kwargs in methods:
        kw_str = ", ".join([f"{k}={format_val(v)}" for k, v in m_kwargs.items() if v is not None])
        chain_strs.append(f"{m_name}({kw_str})" if kw_str else f"{m_name}()")

    if call_info.get("is_batch"):
        collection_type = "LightCurveCollection" if meta["type"] == OBJ_TYPE_LCC else "TargetPixelFileCollection"
        return f"{obj_id} = lk.{collection_type}([item.{'.'.join(chain_strs)} for item in {parent_var}])"
    else:
        return f"{obj_id} = {parent_var}.{'.'.join(chain_strs)}"
