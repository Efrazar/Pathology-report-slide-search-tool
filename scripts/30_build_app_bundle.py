"""Step 30 (Track 3): pack what the demo app needs into app/data/, small enough to commit.

The app runs on a free host with no GPU and about 1 GB of memory, so it never loads a model
or the raw data. Everything it shows is prepared here, once, on your machine.

Parts (run each when its inputs exist):
    python scripts/30_build_app_bundle.py --part reports   # after scripts 01 and 02
    python scripts/30_build_app_bundle.py --part pannuke   # after scripts 10 and 11
    python scripts/30_build_app_bundle.py --part tcga      # after scripts 21, 24 and 11 (tcga and tcga_norm)

reports: the TCGA reports of the four cancer types we score, with their GDC labels
         (app/data/reports.json.gz, a few MB). The app re-runs the parser and the criteria
         on this text live, so a change to the rules shows up in the app with no rebuild.
pannuke: a sample of query tiles (--per-type per tissue type) and their nearest tiles from the
         OTHER folds, searched in the full gallery exactly as in script 13. Only the tiles the
         app can show are packed, as small JPEGs.
tcga:    a sample of query tiles (--per-patient per patient) and their nearest tiles from OTHER
         patients, as in script 22, for the original and the stain-normalised embeddings.

Tiles are packed as JPEG bytes in one .bin file per set, with their offsets in the .json next to
it: thousands of tiny image files would make git slow.

Licences travel with the data: see app/data/README.md.
"""
import argparse
import gzip
import io
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "app" / "data"
PROJECTS = ("TCGA-BRCA", "TCGA-COAD", "TCGA-LUAD", "TCGA-LUSC")

ap = argparse.ArgumentParser()
ap.add_argument("--part", required=True, choices=["reports", "pannuke", "tcga"])
ap.add_argument("--model", default="hoptimus0")
ap.add_argument("--k", type=int, default=10, help="neighbours kept per query tile (10, as in scripts 13 and 22)")
ap.add_argument("--per-type", type=int, default=30, help="pannuke: query tiles per tissue type")
ap.add_argument("--per-patient", type=int, default=6, help="tcga: query tiles per patient")
ap.add_argument("--size", type=int, default=128, help="thumbnail size in pixels")
args = ap.parse_args()
OUT.mkdir(parents=True, exist_ok=True)

if args.part == "reports":
    gdc = {}
    for line in open(ROOT / "data" / "interim" / "gdc_clinical.jsonl"):
        g = json.loads(line)
        gdc[g["patient"]] = g
    rows = []
    for line in open(ROOT / "data" / "interim" / "reports.jsonl"):
        r = json.loads(line)
        g = gdc.get(r["patient"])
        if not g or g["project"] not in PROJECTS:
            continue
        rows.append(dict(patient=r["patient"], text=r["text"],
                         **{k: g.get(k) for k in ("project", "diagnosis", "pT", "pN", "stage")}))
    with gzip.open(OUT / "reports.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(rows, fh)
    size = (OUT / "reports.json.gz").stat().st_size / 1e6
    by = {p: sum(r["project"] == p for r in rows) for p in PROJECTS}
    print(f"wrote {len(rows)} reports ({size:.1f} MB): " + ", ".join(f"{p[5:]} {n}" for p, n in by.items()))


def pack(images, idx, name):
    """JPEG thumbnails of images[idx] into app/data/<name>.bin; returns their byte offsets."""
    from PIL import Image
    offsets, blob = [0], io.BytesIO()
    for i in idx:
        buf = io.BytesIO()
        Image.fromarray(np.asarray(images[i])).resize((args.size, args.size), Image.LANCZOS).save(buf, "JPEG", quality=85)
        blob.write(buf.getvalue())
        offsets.append(blob.tell())
    (OUT / f"{name}.bin").write_bytes(blob.getvalue())
    return offsets


def search(X, block, k):
    """Top-k cosine neighbours of every row of X, never from the same block (fold or patient)."""
    from prss.slides.metrics import l2_normalize
    Z = l2_normalize(X)
    sims = Z @ Z.T
    sims[block[:, None] == block[None, :]] = -np.inf
    nb = np.argsort(-sims, axis=1)[:, :k]
    return nb, np.take_along_axis(sims, nb, axis=1)


def sample(groups, per, rng):
    """Up to `per` indices from each group, in a fixed random order."""
    out = []
    for g in sorted(set(groups)):
        members = np.flatnonzero(groups == g)
        out += sorted(rng.choice(members, min(per, len(members)), replace=False).tolist())
    return np.array(out)


def write_index(name, d):
    json.dump(d, open(OUT / f"{name}.json", "w"))
    mb = sum((OUT / f).stat().st_size for f in [f"{name}.json"] + d["bins"]) / 1e6
    print(f"wrote {name}: {len(d['queries'])} query tiles, {len(d['tiles'])} tiles packed ({mb:.1f} MB)")


rng = np.random.default_rng(0)
if args.part == "pannuke":
    from prss.slides.data import FOLDS, load_fold
    EMB = ROOT / "data" / "interim" / "embeddings"
    X = np.concatenate([np.load(EMB / f"{args.model}_fold{f}.npy") for f in FOLDS])
    types = np.concatenate([np.load(EMB / f"{args.model}_fold{f}_types.npy") for f in FOLDS]).astype(str)
    fold = np.concatenate([np.full(len(np.load(EMB / f"{args.model}_fold{f}_types.npy")), f) for f in FOLDS])
    folds = [load_fold(f)[0] for f in FOLDS]
    starts = np.cumsum([0] + [len(im) for im in folds])
    nb, sim = search(X, fold, args.k)
    q = sample(types, args.per_type, rng)
    keep = sorted(set(q.tolist()) | set(nb[q].ravel().tolist()))
    pos = {g: j for j, g in enumerate(keep)}

    class Images:   # index the 3 folds as one array without loading them
        def __getitem__(self, i):
            f = int(np.searchsorted(starts, i, side="right") - 1)
            return folds[f][i - starts[f]]
    offsets = pack(Images(), keep, "pannuke_tiles")
    tiles = [dict(type=types[g], fold=int(fold[g])) for g in keep]
    # the chance line, as in script 13: share of the query's tissue among tiles of the other folds
    chance = {t: float(np.mean([(types[fold != f] == t).mean() for f in FOLDS])) for t in sorted(set(types))}
    write_index("pannuke", dict(model=args.model, k=args.k, bins=["pannuke_tiles.bin"], offsets=offsets, tiles=tiles,
                                queries=[dict(tile=pos[g], nb=[pos[int(n)] for n in nb[g]], sim=np.round(sim[g], 3).tolist())
                                         for g in q.tolist()], chance=chance))

if args.part == "tcga":
    import pandas as pd
    from prss.slides.data import TCGA_TILES, TCGA_TILES_NORM
    EMB = ROOT / "data" / "interim" / "embeddings"
    meta = pd.read_csv(TCGA_TILES / "meta.csv", dtype=str)
    patient = meta.patient.to_numpy()
    q = sample(patient, args.per_patient, rng)
    found = {}
    for part in ("tcga", "tcga_norm"):
        nb, sim = search(np.load(EMB / f"{args.model}_{part}.npy"), patient, args.k)
        found[part] = (nb, sim)
    keep = sorted(set(q.tolist()) | {int(n) for part in found for n in found[part][0][q].ravel()})
    pos = {g: j for j, g in enumerate(keep)}
    offsets = {part: pack(np.load(root / "images.npy", mmap_mode="r"), keep, f"{part}_tiles")
               for part, root in (("tcga", TCGA_TILES), ("tcga_norm", TCGA_TILES_NORM))}
    scan = {}
    sm = ROOT / "results" / "tcga_slide_metadata.json"
    if sm.exists():
        scan = pd.read_json(sm).set_index("patient")["scanner_id"].fillna("unknown").to_dict()
    site = meta.site.to_numpy()
    chance = {s: float((site == s).mean()) for s in sorted(set(site))}
    write_index("tcga", dict(model=args.model, k=args.k, bins=["tcga_tiles.bin", "tcga_norm_tiles.bin"], offsets=offsets,
                             tiles=[dict(site=site[g], patient=patient[g], scanner=scan.get(patient[g], "unknown")) for g in keep],
                             queries=[dict(tile=pos[g], **{part: dict(nb=[pos[int(n)] for n in found[part][0][g]],
                                                                       sim=np.round(found[part][1][g], 3).tolist())
                                                           for part in found}) for g in q.tolist()],
                             chance=chance))
