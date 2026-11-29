import pandas as pd
import streamlit as st

from common import facts, footer, load_reports, report_box
from prss.reports.criteria import INFO
from prss.reports.explain import evaluate, gdc_decision, spans

st.title("Find patients")
reports = load_reports()
if reports is None:
    st.error("No report bundle yet. Build it with: python scripts/30_build_app_bundle.py --part reports")
    st.stop()


@st.cache_data(show_spinner="Reading the reports (once per server start)...")
def table():
    """One row per (patient, criterion of the patient's cancer type): what the engine and GDC say."""
    out = []
    for i, r in enumerate(reports):
        res = evaluate(r["project"], r["text"])
        for name, (_, project, _) in INFO.items():
            if project == r["project"]:
                out.append(dict(i=i, criterion=name, patient=r["patient"], engine=name in res["met"],
                                gdc=gdc_decision(name, r), T=res["row"]["pT"], N=res["row"]["pN"],
                                gdc_T=r["pT"], gdc_N=r["pN"]))
    return pd.DataFrame(out)


df = table()
labels = {name: label for name, (label, _, _) in INFO.items()}
name = st.selectbox("Trial criterion", list(labels), format_func=labels.get)
d = df[df.criterion == name]
judged = d[d.gdc.notna()]
tp = int((judged.engine & (judged.gdc == True)).sum())
fp = int((judged.engine & (judged.gdc == False)).sum())
fn = int((~judged.engine & (judged.gdc == True)).sum())
p = tp / (tp + fp) if tp + fp else 0
rc = tp / (tp + fn) if tp + fn else 0

c = st.columns(4)
c[0].metric("Flagged by the engine", int(d.engine.sum()), help=f"out of {len(d)} {INFO[name][1][5:]} reports")
c[1].metric("Precision", f"{p:.0%}", help="Of the flagged patients GDC can judge, the share GDC also includes")
c[2].metric("Recall", f"{rc:.0%}", help="Of the patients GDC includes, the share the engine flagged")
c[3].metric("GDC can judge", len(judged), help="Patients whose GDC record has the T or N this criterion needs")

views = {
    "Flagged by the engine": d.engine,
    "Engine and GDC agree: yes": d.engine & (d.gdc == True),
    "Engine yes, GDC no": d.engine & (d.gdc == False),
    "Engine no, GDC yes (missed)": ~d.engine & (d.gdc == True),
}
view = st.radio("Show", list(views), horizontal=True)
shown = d[views[view]].reset_index(drop=True)
verdict = {True: "yes", False: "no", None: "can't judge"}
grid = pd.DataFrame({
    "Patient": shown.patient,
    "Engine": shown.engine.map({True: "yes", False: "no"}),
    "GDC": shown.gdc.map(lambda v: verdict[None if pd.isna(v) else bool(v)]),
    "T read": shown["T"], "N read": shown["N"],
    "GDC T": shown.gdc_T, "GDC N": shown.gdc_N,
})
st.caption(f"{len(shown)} patients. Click a row to read the report.")
sel = st.dataframe(grid, hide_index=True, width="stretch", height=280,
                   on_select="rerun", selection_mode="single-row")

rows = sel.selection.rows
if rows:
    r = reports[int(shown.i[rows[0]])]
    res = evaluate(r["project"], r["text"])
    ev = res["met"].get(name)
    st.subheader(r["patient"])
    a, b = st.columns(2)
    facts(a, "What the engine read", {"T": res["row"]["pT"], "N": res["row"]["pN"],
                                      "Positive lymph nodes": res["row"]["nodes_pos"],
                                      "Tumour size (mm)": res["row"]["size_mm"]})
    if ev:
        facts(a, "Evidence for this criterion", ev)
    facts(b, "GDC labels", {"T": r["pT"], "N": r["pN"], "Stage": r["stage"], "Diagnosis": r["diagnosis"]})
    report_box(r["text"], spans(r["text"], res, ev))
footer()
