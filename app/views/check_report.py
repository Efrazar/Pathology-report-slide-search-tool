import streamlit as st

from common import facts, footer, report_box
from prss.reports.criteria import INFO
from prss.reports.explain import evaluate, spans

# A made-up report in the style of the real ones (one long line, headings mid-text).
EXAMPLE = ("Clinical History: Left breast mass. Specimen: Left breast, modified radical mastectomy. "
           "FINAL DIAGNOSIS: Histologic Type: Invasive ductal carcinoma. Histologic Grade: Nottingham grade 2. "
           "Tumor Size: 2.6 x 2.1 x 1.8 cm. Margins: Free of tumor. Lymphovascular Invasion: Present. "
           "Lymph Nodes: Metastatic carcinoma in 3 of 14 lymph nodes positive. "
           "Pathologic Staging (pTNM): pT2 pN1a pMX.")

st.title("Check a report")
st.caption("Nothing you paste is stored. The report is read by the same rules as the Find patients page.")
projects = {"TCGA-BRCA": "Breast", "TCGA-COAD": "Colon", "TCGA-LUAD": "Lung adenocarcinoma",
            "TCGA-LUSC": "Lung squamous cell"}
project = st.selectbox("Cancer type", list(projects), format_func=projects.get)
text = st.text_area("Pathology report", EXAMPLE, height=180)

if text.strip():
    res = evaluate(project, text)
    r = res["row"]
    a, b = st.columns(2)
    a.markdown("**Fields found**")
    a.dataframe({"Field": list(res["parsed"]["fields"]), "Value": list(res["parsed"]["fields"].values())},
                hide_index=True, width="stretch")
    facts(b, "Values the criteria use", {"T": r["pT"], "N": r["pN"], "Positive lymph nodes": r["nodes_pos"],
                                         "Tumour size (mm)": r["size_mm"]})
    b.markdown("**Trial criteria for this cancer type**")
    for name, (label, p, _) in INFO.items():
        if p == project:
            ev = res["met"].get(name)
            b.markdown(f"{'✅' if ev else '❌'} {label}")
            if ev:
                b.caption("Evidence: " + "; ".join(f"{k}: {v}" for k, v in ev.items()))
    ev_all = {k: v for e in res["met"].values() for k, v in e.items()}
    report_box(text, spans(text, res, ev_all))
footer()
