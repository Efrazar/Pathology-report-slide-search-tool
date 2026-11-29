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
    st.caption(f"{NOTE} Data: TCGA-Reports (CC BY 4.0, Kefeli & Tatonetti 2024) and NCI GDC labels. "
               "Source: [github.com/Efrazar/Pathology-report-slide-search-tool]"
               "(https://github.com/Efrazar/Pathology-report-slide-search-tool)")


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
