import streamlit as st

from common import footer, load_tiles, pick, result, tile_bytes

st.title("Same hospital?")
st.markdown("""
A similar-slide search should find **similar tissue**. These are breast cancer tiles from 72 TCGA
patients at 6 hospitals. For a query tile, the search below only looks at **other patients**, and
colours each result by hospital. If the model ignored where a slide was made, results from the
query's own hospital would appear about as often as that hospital's share of the tiles.
""")
index, bins = load_tiles("tcga")
if index is None:
    st.error("No tile bundle yet. Build it with: python scripts/30_build_app_bundle.py --part tcga")
    st.stop()

norm = st.toggle("Stain-normalised (every slide mapped to the same H&E colours)")
part = "tcga_norm" if norm else "tcga"
r = result("site_bias_tcga_norm" if norm else "site_bias")
if r:
    c = st.columns(3)
    c[0].metric("Top 10 from the same hospital", f"{r['search']['same_site']:.0%}",
                help="All 4,608 tiles, neighbours from other patients only")
    c[1].metric("Expected if the model ignored the hospital", f"{r['search']['chance']:.0%}")
    c[2].metric("Hospital guessed from the tissue, per patient", f"{r['probe']['patient_accuracy']:.0%}",
                help=f"Linear probe, patient-grouped cross-validation; chance {1 / len(r['sites']):.0%}")

blob, offsets, tiles = bins[f"{part}_tiles.bin"], index["offsets"][part], index["tiles"]
sites = sorted(index["chance"])
site = st.selectbox("Hospital of the query (TCGA tissue source site code)", sites)
qs = [q for q in index["queries"] if tiles[q["tile"]]["site"] == site]
q = qs[pick(f"tcga_{site}", len(qs))]
found = q[part]
qt = tiles[q["tile"]]
same = sum(tiles[n]["site"] == site for n in found["nb"])

a, b = st.columns([1, 3])
a.image(tile_bytes(blob, offsets, q["tile"]), width="stretch", caption=f"Query: hospital {site}, patient {qt['patient']}")
b.markdown(f"**{same} of its {len(found['nb'])} nearest tiles from other patients come from hospital {site}.**  \n"
           f"If the search were blind to the hospital, you would expect about "
           f"{index['chance'][site] * len(found['nb']):.1f}. Scanner of this slide: `{qt['scanner']}`.")
cols = st.columns(5)
for j, (n, s) in enumerate(zip(found["nb"], found["sim"])):
    t = tiles[n]
    cols[j % 5].image(tile_bytes(blob, offsets, n), width=130,
                      caption=f"{'🟥 same hospital' if t['site'] == site else '⬜ ' + t['site']} · {s:.2f}")

st.markdown("""
**Why it matters.** Without a correction, "similar slides" leans towards slides from the same
hospital and scanning batch. Colour correction removes only a little of it. A8 is an outlier: its
slides were probably scanned at a different pixel size. Full study and caveats in the
[README](https://github.com/Efrazar/Pathology-report-slide-search-tool#results-so-far-track-2b-can-the-model-tell-which-hospital-a-slide-came-from).
""")
st.caption("Tiles from TCGA-BRCA diagnostic slides (NCI GDC, open access), shown at 128 px.")
footer()
