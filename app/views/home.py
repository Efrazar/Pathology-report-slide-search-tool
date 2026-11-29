import streamlit as st

from common import NOTE, footer, load_reports

n = len(load_reports() or [])

st.title("Find the right patients")
st.markdown(f"""
A clinical trial needs patients who meet precise criteria, such as *breast cancer, node-positive,
tumour over 20 mm*. Those facts usually sit in free-text pathology reports. This demo shows a
rule-based engine that reads real reports and picks out those patients, and how often it agrees
with curated labels.

**Pages**
- **Find patients**: pick a trial criterion and see which patients the
  engine flags among {n:,} public TCGA reports. For each patient you see the words in the report that the decision came from,
  and whether the curated GDC labels agree.
- **Check a report**: paste a report and see what the engine reads from it.

**How well it works**, on 5 criteria over 4 cancer types: when the engine flags a patient, the
labels agree 94 to 97% of the time. It misses 8 to 40% of the patients the labels
include, mostly because the T or N stage is not written anywhere it can find. Full numbers and
method are in the [README](https://github.com/Efrazar/Pathology-report-slide-search-tool#results-so-far-track-1).

**Where it comes from.** It rebuilds a module from the DNA Forge AI x Bio Hackathon (November
2026), using public data only. The hackathon reports were computer-generated and very regular;
these are real, OCR'd reports with no line breaks, typos and amended stagings.

> {NOTE}
""")
footer()
