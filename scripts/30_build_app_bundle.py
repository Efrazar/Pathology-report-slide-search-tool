"""Step 30 (Track 3): pack what the demo app needs into app/data/, small enough to commit.

The app runs on a free host with no GPU and about 1 GB of memory, so it never loads a model
or the raw data. Everything it shows is prepared here, once, on your machine.

Parts (run each when its inputs exist):
    python scripts/30_build_app_bundle.py --part reports   # after scripts 01 and 02

reports: the TCGA reports of the four cancer types we score, with their GDC labels
         (app/data/reports.json.gz, a few MB). The app re-runs the parser and the criteria
         on this text live, so a change to the rules shows up in the app with no rebuild.

Licences travel with the data: see app/data/README.md.
"""
import argparse
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "app" / "data"
PROJECTS = ("TCGA-BRCA", "TCGA-COAD", "TCGA-LUAD", "TCGA-LUSC")

ap = argparse.ArgumentParser()
ap.add_argument("--part", required=True, choices=["reports"])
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
