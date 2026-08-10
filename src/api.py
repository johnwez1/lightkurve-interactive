import urllib.request
import xml.etree.ElementTree as ET
import re
import time
import streamlit as st
import lightkurve as lk

def _safe_lk_search(search_fn, target, **kwargs):
    for attempt in range(2):
        try:
            return search_fn(target, **kwargs)
        except Exception as e:
            if attempt == 1:
                st.error(f"MAST Remote Service Error: {e}")
                return None
            time.sleep(1)

@st.cache_resource(show_spinner=False)
def search_data(target: str, sequence_nums: list[int] | int | None, mission: str | None, author: str | None, data_mode: str):
    kwargs = {"target": target}
    if mission and mission != "All":
        kwargs["mission"] = mission
    if author and author != "All":
        kwargs["author"] = author

    seq_val = None
    if sequence_nums is not None:
        if isinstance(sequence_nums, list):
            seq_val = [int(x) for x in sequence_nums] if len(sequence_nums) > 1 else (int(sequence_nums[0]) if len(sequence_nums) == 1 else None)
        else:
            seq_val = int(sequence_nums)

    lk_kwargs = dict(kwargs)
    del lk_kwargs["target"]

    search = None
    try:
        if data_mode == "Pre-processed Light Curve":
            if seq_val is not None:
                if mission == "Kepler":
                    search = _safe_lk_search(lk.search_lightcurve, target, quarter=seq_val, **lk_kwargs)
                    kwargs["quarter"] = seq_val
                elif mission == "K2":
                    search = _safe_lk_search(lk.search_lightcurve, target, campaign=seq_val, **lk_kwargs)
                    kwargs["campaign"] = seq_val
                elif mission == "TESS":
                    search = _safe_lk_search(lk.search_lightcurve, target, sector=seq_val, **lk_kwargs)
                    kwargs["sector"] = seq_val
                else:
                    search = _safe_lk_search(lk.search_lightcurve, target, sector=seq_val, **lk_kwargs)
                    kwargs["sector"] = seq_val
                    if search is not None and len(search) == 0:
                        search = _safe_lk_search(lk.search_lightcurve, target, quarter=seq_val, **lk_kwargs)
                        kwargs["quarter"] = seq_val
                    if search is not None and len(search) == 0:
                        search = _safe_lk_search(lk.search_lightcurve, target, campaign=seq_val, **lk_kwargs)
                        kwargs["campaign"] = seq_val
            else:
                search = _safe_lk_search(lk.search_lightcurve, target, **lk_kwargs)

        elif data_mode == "Official Target Pixel File":
            if seq_val is not None:
                if mission == "Kepler":
                    search = _safe_lk_search(lk.search_targetpixelfile, target, quarter=seq_val, **lk_kwargs)
                    kwargs["quarter"] = seq_val
                elif mission == "K2":
                    search = _safe_lk_search(lk.search_targetpixelfile, target, campaign=seq_val, **lk_kwargs)
                    kwargs["campaign"] = seq_val
                elif mission == "TESS":
                    search = _safe_lk_search(lk.search_targetpixelfile, target, sector=seq_val, **lk_kwargs)
                    kwargs["sector"] = seq_val
                else:
                    search = _safe_lk_search(lk.search_targetpixelfile, target, sector=seq_val, **lk_kwargs)
                    kwargs["sector"] = seq_val
                    if search is not None and len(search) == 0:
                        search = _safe_lk_search(lk.search_targetpixelfile, target, quarter=seq_val, **lk_kwargs)
                        kwargs["quarter"] = seq_val
                    if search is not None and len(search) == 0:
                        search = _safe_lk_search(lk.search_targetpixelfile, target, campaign=seq_val, **lk_kwargs)
                        kwargs["campaign"] = seq_val
            else:
                search = _safe_lk_search(lk.search_targetpixelfile, target, **lk_kwargs)

        else:
            tc_kwargs = {}
            if seq_val is not None:
                tc_kwargs["sector"] = seq_val
                kwargs["sector"] = seq_val
            search = _safe_lk_search(lk.search_tesscut, target, **tc_kwargs)
    except Exception as e:
        st.error(f"MAST Search failed: {e}")
        return None

    if search is not None and len(search) > 0:
        search.search_kwargs = kwargs
        return search
    return None

def is_tesscut_search(sr) -> bool:
    if hasattr(sr, "table") and sr.table is not None:
        if "author" in sr.table.colnames:
            if any(str(a).strip().lower() == "tesscut" for a in sr.table["author"]):
                return True
        if "provenance_name" in sr.table.colnames:
            if any(str(p).strip().lower() == "tesscut" for p in sr.table["provenance_name"]):
                return True
        if "productFilename" in sr.table.colnames:
            if any("tesscut" in str(f).lower() for f in sr.table["productFilename"]):
                return True
    return False

def download_from_search(search_result, indices: list[int] | None, quality_bitmask: str, cutout_size: int = 15):
    bitmask_val = 0 if quality_bitmask == "none" else quality_bitmask
    
    if indices is not None and len(indices) > 0:
        sub_sr = search_result[indices]
    else:
        sub_sr = search_result

    if len(sub_sr) == 0:
        return None

    is_tesscut = is_tesscut_search(sub_sr)
    c_size = int(cutout_size) if cutout_size else 15
    
    for attempt in range(2):
        try:
            if len(sub_sr) == 1:
                if is_tesscut:
                    try:
                        item = sub_sr[0].download(cutout_size=c_size, quality_bitmask=bitmask_val)
                    except TypeError:
                        item = sub_sr[0].download(quality_bitmask=bitmask_val)
                else:
                    item = sub_sr[0].download(quality_bitmask=bitmask_val)
                return item
            else:
                if is_tesscut:
                    try:
                        coll = sub_sr.download_all(cutout_size=c_size, quality_bitmask=bitmask_val)
                    except TypeError:
                        coll = sub_sr.download_all(quality_bitmask=bitmask_val)
                else:
                    coll = sub_sr.download_all(quality_bitmask=bitmask_val)
                return coll
        except Exception as e:
            if attempt == 1:
                st.error(f"MAST Download Error: {e}")
                return None
            time.sleep(1)

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_arxiv_news_feed():
    # Increased max_results from 30 to 200 to cast a wider net for explicit target mentions
    url = 'https://export.arxiv.org/api/query?search_query=cat:astro-ph.EP&start=0&max_results=200&sortBy=submittedDate&sortOrder=descending'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            xml_data = resp.read()
            root = ET.fromstring(xml_data)
            ns = {'atom': 'http://www.w3.org/2005/Atom'}
            entries = root.findall('atom:entry', ns)
            papers = []
            
            # Broadened regex to catch variations with/without hyphens/spaces and added TRAPPIST
            pattern = re.compile(r'\b(TIC\s*\d+|TOI-?\s*\d+|KIC\s*\d+|Kepler-?\s*\d+|EPIC\s*\d+|HD\s*\d+|GJ\s*\d+|LHS\s*\d+|WASP-?\s*\d+|K2-?\s*\d+|TRAPPIST-?\s*\d+)\b', re.IGNORECASE)
            
            for entry in entries:
                t = entry.find('atom:title', ns)
                l = entry.find('atom:id', ns)
                s = entry.find('atom:summary', ns)
                title = t.text.strip().replace('\n', ' ') if t is not None and t.text else 'Untitled'
                link = l.text.strip() if l is not None and l.text else '#'
                summary = s.text.strip().replace('\n', ' ') if s is not None and s.text else ''
                matches = sorted(list(set([m.strip() for m in pattern.findall(f'{title} {summary}')])))
                if matches:
                    papers.append({
                        'title': title,
                        'link': link,
                        'targets': matches
                    })
            return papers
    except Exception:
        return []

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_emac_news_feed():
    url = 'https://emac.gsfc.nasa.gov/news/rss/'
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as resp:
            xml_data = resp.read()
            root = ET.fromstring(xml_data)
            items = []
            for item in root.findall('.//item')[:5]:
                t = item.find('title')
                l = item.find('link')
                d = item.find('pubDate')
                items.append({
                    'title': t.text.strip() if t is not None and t.text else 'Untitled',
                    'link': l.text.strip() if l is not None and l.text else '#',
                    'pubDate': d.text.strip() if d is not None and d.text else ''
                })
            return items
    except Exception:
        return []
