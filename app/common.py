"""Shared bits for the app pages: paths, the bundle loaders, the research-only note."""
import gzip
import json
import sys
from pathlib import Path

import streamlit as st

APP = Path(__file__).resolve().parent
ROOT = APP.parent
DATA = APP / "data"
sys.path.insert(0, str(ROOT / "src"))   # the prss package, without needing pip install -e .

NOTE = "Research demo on public data. Not for clinical decisions."


def footer():
    st.divider()
    st.caption(f"{NOTE} Public data only: TCGA-Reports (CC BY 4.0, Kefeli & Tatonetti 2024), NCI GDC "
               "(TCGA Research Network), PanNuke (CC BY-NC-SA 4.0, Gamper et al.); model H-optimus-0 (Bioptimus). "
               "[Data licences](https://github.com/Efrazar/Pathology-report-slide-search-tool/blob/main/app/data/README.md) · "
               "[Source code](https://github.com/Efrazar/Pathology-report-slide-search-tool)")


@st.cache_data(show_spinner="Loading reports...")
def load_reports():
    path = DATA / "reports.json.gz"
    if not path.exists():
        return None
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)



def facts(col, title, d):
    """A short list of facts; missing values show as a dash."""
    col.markdown(f"**{title}**  \n" + "  \n".join(
        f"{k}: {'–' if v is None or v == '' else v}" for k, v in d.items()))


BOX = "padding:12px;border:1px solid #8884;border-radius:6px;line-height:1.6"


def report_box(text, marks):
    """The words the decision came from, in context, with the full report one click away."""
    from prss.reports.explain import excerpts_html, highlight_html
    st.markdown("**Where in the report** (highlighted: the staging and the evidence)")
    if marks:
        st.markdown(f"<div style='{BOX}'>{excerpts_html(text, marks)}</div>", unsafe_allow_html=True)
    else:
        st.caption("Nothing highlighted: the engine found no staging or evidence text in this report.")
    with st.expander("Full report"):
        st.markdown(f"<div style='{BOX};max-height:420px;overflow-y:auto'>{highlight_html(text, marks)}</div>",
                    unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading tiles...")
def load_tiles(name):
    """(index, {bin name: bytes}) for a tile set packed by script 30, or (None, None) if missing."""
    path = DATA / f"{name}.json"
    if not path.exists():
        return None, None
    index = json.loads(path.read_text())
    return index, {b: (DATA / b).read_bytes() for b in index["bins"]}


def tile_bytes(blob, offsets, i):
    return blob[offsets[i]:offsets[i + 1]]


@st.cache_data
def result(name):
    """A committed results/<name>.json, or None."""
    path = ROOT / "results" / f"{name}.json"
    return json.loads(path.read_text()) if path.exists() else None


def pick(key, n):
    """Which of n query tiles to show; a button moves to another one at random."""
    import random
    if key not in st.session_state or st.session_state[key] >= n:
        st.session_state[key] = 0
    if st.button("Show another tile", key=f"{key}_btn"):
        st.session_state[key] = random.randrange(n)
    return st.session_state[key]
