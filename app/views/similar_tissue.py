import streamlit as st

from common import footer, load_tiles, pick, result, tile_bytes

st.title("Similar tissue")
st.markdown("""
Each tile is turned into a vector by **H-optimus-0**, an open pathology foundation model, without
any training on this data. Tiles whose vectors point the same way look alike to the model. Here a
query tile is compared with the PanNuke tiles of the **other two folds**, and its nearest tiles are
shown. A green tick means the same tissue type as the query.
""")
index, bins = load_tiles("pannuke")
if index is None:
    st.error("No tile bundle yet. Build it with: python scripts/30_build_app_bundle.py --part pannuke")
    st.stop()

r = result("similar_tiles")
if r:
    m = r["mean"]
    c = st.columns(4)
    c[0].metric("Nearest tile is the same tissue", f"{m['p@1']:.0%}", help="Precision at 1, all 7,901 tiles, 3 fold rotations")
    c[1].metric("Of the 10 nearest", f"{m['p@10']:.0%}", help="Precision at 10")
    c[2].metric("Random ranking", f"{m['chance']:.0%}", help="What a search that knew nothing would score")
    c[3].metric("Tissue types", len(index["chance"]))

blob, offsets, tiles = bins["pannuke_tiles.bin"], index["offsets"], index["tiles"]
types = sorted({tiles[q["tile"]]["type"] for q in index["queries"]})
t = st.selectbox("Tissue type of the query", types, format_func=lambda x: x.replace("_", " "))
name = t.replace("_", " ")
qs = [q for q in index["queries"] if tiles[q["tile"]]["type"] == t]
q = qs[pick(f"pannuke_{t}", len(qs))]

hits = sum(tiles[n]["type"] == t for n in q["nb"])
a, b = st.columns([1, 3])
a.image(tile_bytes(blob, offsets, q["tile"]), caption=f"Query: {name}, fold {tiles[q['tile']]['fold']}", width="stretch")
b.markdown(f"**{hits} of its {len(q['nb'])} nearest tiles are {name}.**  \n"
           f"By chance you would expect {index['chance'][t]:.0%} ({index['chance'][t] * len(q['nb']):.1f} of {len(q['nb'])}), "
           f"because that is the share of {name} tiles in the other folds.")
cols = st.columns(5)
for j, (n, s) in enumerate(zip(q["nb"], q["sim"])):
    same = tiles[n]["type"] == t
    cols[j % 5].image(tile_bytes(blob, offsets, n), width=130,
                      caption=f"{'✅' if same else '❌'} {tiles[n]['type'].replace('_', ' ')} · similarity {s:.2f}")
st.caption("Tiles from PanNuke (CC BY-NC-SA 4.0, Gamper et al.), shown at 128 px. "
           "PanNuke's folds may not keep every patient's tiles apart, see the README limitations.")
footer()
