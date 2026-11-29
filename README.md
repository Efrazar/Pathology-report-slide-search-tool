# Pathology report and slide search tool

Find trial-eligible patients in free-text pathology reports, and find similar tissue slides, using only public data.

This project continues my module from the DNA Forge AI x Bio Hackathon (November 2026), see [Hackathon_events](https://github.com/Efrazar/Hackathon_events). There, a rule-based criteria engine scored a mean F1 of 1.000 on 30 trial criteria, but the reports were computer-generated and very regular. The question here is what it takes to make the same approach hold up on real, messy pathology reports, and then to rebuild the slide side with open pathology foundation models.

**Live demo: [efrazar-pathology-classifier.streamlit.app](https://efrazar-pathology-classifier.streamlit.app)**

> Research project on public data. No medical claims; not for clinical decisions.

## Status

| Track | What | Status |
|---|---|---|
| 1. Reports | Trial criteria and T/N stage from TCGA pathology reports, scored against GDC clinical labels | Results below: mean F1 0.83 on 5 criteria, precision 94–97% |
| 2. Slides | Organ classification and similar-slide search with an open foundation model; site-bias study | Baseline results below: 97.6% organ accuracy, precision at 1 of 0.98, frozen H-optimus-0 on PanNuke. Site-bias study done: the model recognises the hospital (89% of patients, chance 17%), and stain normalisation removes only a small part of it |
| 3. Demo | Public Streamlit app on the public results | **Live: [efrazar-pathology-classifier.streamlit.app](https://efrazar-pathology-classifier.streamlit.app)** (find patients, check a report, similar tissue, same hospital) |

## Results so far (Track 1)

### Trial criteria: does the report text pick the same patients as the curated labels?

The same criterion functions run twice per patient: once on what the parser extracted from the report, once on the GDC labels. Only patients of the criterion's cancer type whose GDC record can decide it are counted.

| Criterion | Patients judged | Qualify per GDC | Precision | Recall | F1 |
|---|---|---|---|---|---|
| Colon, pT4 | 351 | 39 | 97% | 92% | 0.95 |
| Colon, node-positive (stage III, unless metastatic) | 351 | 134 | 96% | 82% | 0.88 |
| Lung adenocarcinoma, node-positive | 379 | 121 | 94% | 69% | 0.80 |
| Lung squamous, pT3 or higher | 391 | 66 | 96% | 68% | 0.80 |
| Breast, node-positive and over 20 mm | 944 | 374 | 97% | 60% | 0.74 |
| **Mean** | | | | | **0.83** |

The hackathon scored a mean F1 of 1.00 with the same kind of rules on synthetic reports. On real reports, **precision stays at 94–97%**: when the engine flags a patient, GDC agrees about 19 times in 20. **Recall varies from 60% to 92%** and tracks how often the T or N stage can be found in the text at all (below). Full numbers: [`results/criteria_scores.json`](results/criteria_scores.json).

### T and N extraction

2,408 TCGA pathology reports from four cancer types, OCR text from the [TCGA-Reports](https://data.mendeley.com/datasets/hyg5xkznpx/1) corpus. "Labels" are the pathologic T and N categories in the NCI Genomic Data Commons (GDC). Scores compare main categories (T2a and T2b both count as T2).

| Cancer type | Reports with a GDC label | T end-to-end | N end-to-end | Accuracy when a value is found (T / N) |
|---|---|---|---|---|
| Colon (COAD) | 351 | 91% | 77% | 98% / 98% |
| Lung adenocarcinoma (LUAD) | 380 | 74% | 67% | 95% / 97% |
| Lung squamous (LUSC) | 391 | 64% | 61% | 97% / 98% |
| Breast (BRCA) | 945 | 59% | 54% | 95% / 96% |

End-to-end = correct values / all labelled reports, so a value we fail to find counts as a miss. Full numbers: [`results/tnm_scores.json`](results/tnm_scores.json).

**How we got here.** The hackathon parser, unchanged, found labelled fields in **2%** of these reports. The synthetic hackathon reports had one field per line, and this corpus has no line breaks at all. Each fix afterwards came from reading the reports the code got wrong:

1. Headings are now found anywhere in the text, with a synonym table built from the most common unmatched headings. Reports with no labelled fields fell from 98% to 19%.
2. T and N are now read when written without the "p" ("T3N0MX", "T2, NO, MX"), with spaces ("p T 3"), or with OCR's letter O for zero ("pNO").
3. A T in the staging line is now preferred over a passing mention ("Visceral pleural invasion: present (pT2)").

Accuracy when a value was found stayed at 95–98% throughout. The gains came from finding more, not from loosening the rules.

**Limitations.**
- GDC labels are not ground truth. In a manual review of 15 disagreements, about half were reports that clearly state a different stage from GDC, for example an amended report that corrects the staging. GDC may draw on sources beyond the report. 15 cases is a small sample, so this is a lead to follow up, not a measured error rate.
- Some reports contain no staging at all, so no text method can reach 100% end-to-end.
- Only four cancer types and five criteria, all built on T and N, because those are the fields GDC labels for every case. Criteria on receptors (ER/PR/HER2), margins or histology need other labels and are not scored yet.
- The 255 criteria disagreements have not yet been reviewed by hand, so the split between our misses and label problems is unknown for the criteria.

## Results so far (Track 2)

7,901 H&E tiles (256 x 256 pixels, 19 tissue types) from [PanNuke](https://warwick.ac.uk/fac/cross_fac/tia/data/pannuke), embedded once with the frozen [H-optimus-0](https://huggingface.co/bioptimus/H-optimus-0) foundation model (fp16 on an RTX 2080 Ti: about 2 minutes, 5.1 GB GPU memory). Nothing in the foundation model was trained. PanNuke's 3 official folds keep training and test tiles apart, and every number is the mean of 3 rotations.

### Organ classification: a linear probe

A logistic regression trained on the embeddings of one fold, tuned on a second, scored on the third.

| Metric | Mean of 3 rotations |
|---|---|
| Accuracy | 97.6% |
| Balanced accuracy (each tissue type counts equally) | 94.7% |
| Macro F1 | 0.949 |

16 of 19 tissue types have an F1 of 0.95 or more. The weak ones are **bladder (0.68)** and **uterus (0.86)**. Uterus follows the training data: fold 2 holds only 6 uterus tiles, and the rotation trained on it scores 0.62 for uterus, against 0.95 and 1.00 in the others. Bladder does not follow it as neatly: its worst rotation (0.33) trained on 61 bladder tiles. Most missed bladder tiles were called pancreatic, prostate or bile duct, while few tiles were wrongly called bladder. So the model does not confuse other tissues with bladder, but it misses a share of real bladder tiles. Full numbers and confusion matrices: [`results/organ_probe.json`](results/organ_probe.json).

### Similar-tile search

For each tile, its nearest tiles by cosine similarity of the embeddings, searched in a different fold. A hit is a neighbour of the same tissue type, scored the way the hackathon scored similar slides.

| | Precision at 1 | at 5 | at 10 |
|---|---|---|---|
| H-optimus-0, across folds | **0.977** | **0.904** | **0.824** |
| Random ranking (chance) | 0.140 | 0.140 | 0.140 |
| Best possible, given how many tiles of each type the gallery holds | 1.000 | 1.000 | 0.999 |
| Same fold (neighbouring tiles may match each other) | 0.988 | 0.934 | 0.855 |

The nearest tile is the same tissue 98% of the time, against 14% by chance. Precision falls to 0.82 at 10, and the gallery size does not explain it (a perfect search would still reach 0.999), so the further neighbours really do include similar-looking tissue of other types. Searching within the same fold adds only about 0.01 to 0.03. Full numbers: [`results/similar_tiles.json`](results/similar_tiles.json).

**Limitations.**
- These are small, curated tiles, not whole slides. The hackathon scored 89.6% organ accuracy and 0.88 to 0.89 precision on the organizers' slides; the numbers here are higher, but on an easier and different task, so they are not a rematch.
- H-optimus-0 was trained at about 20x magnification and PanNuke is mostly 40x. The tiles are only resized to the model's input size, so they look more zoomed in than the model is used to. The scores are high anyway; a 2x downscale is an untested option.
- I have not checked whether PanNuke's folds keep each patient's or slide's tiles apart. The small gap between same-fold and across-fold search suggests leakage is minor, but it is not proof.
- The regularisation strength C reached the top of its range (100) in two of three rotations. Going from C=1 to C=100 only moved accuracy from 97.3% to 97.6%, so a wider search is unlikely to change the picture.
- PanNuke is CC BY-NC-SA: these results are for non-commercial research.

## Results so far (Track 2b): can the model tell which hospital a slide came from?

If similar-slide search partly finds "same hospital" instead of "similar tissue", a search tool would quietly favour patients from the lab the query came from. To test this, I took 72 open [TCGA-BRCA](https://portal.gdc.cancer.gov/projects/TCGA-BRCA) diagnostic slides: 6 hospitals (tissue source sites A2, A8, AR, BH, D8, E2), 12 patients each, one slide per patient, and 64 tissue tiles per slide at 0.5 µm/px (4,608 tiles). Every tile was embedded with the same frozen H-optimus-0. Two tests ([`scripts/22_site_bias.py`](scripts/22_site_bias.py)):

- **Site probe.** A logistic regression predicts the hospital from a tile's embedding. Each patient's tiles stay on one side of every split, so the probe can't win by recognising the patient. A re-run with hospital labels shuffled between patients shows what "no signal" scores.
- **Search check.** For each tile, its 10 nearest tiles from *other* patients. How many come from the same hospital, against that hospital's share of the gallery (chance)?

| Run | Hospitals | Probe per tile | Probe per patient | Probe chance | Search: same hospital | Search chance |
|---|---|---|---|---|---|---|
| All slides | 6 | 83.5% | 88.9% | 16.7% | 64.0% | 15.5% |
| Without A8 | 5 | 82.7% | 88.3% | 20.0% | 57.1% | 18.6% |
| Stain-normalised | 6 | 75.5% | 77.8% | 16.7% | 59.0% | 15.5% |
| Stain-normalised, without A8 | 5 | 73.6% | 78.3% | 20.0% | 51.4% | 18.6% |
| One scanner only (AR, D8, E2) | 3 | 96.6% | 100% | 33.3% | 80.5% | 32.0% |
| One scanner, stain-normalised | 3 | 92.9% | 96.2% | 33.3% | 74.8% | 32.0% |

Search, share of the 10 nearest tiles (other patients) from the same hospital:

| | A2 | A8 | AR | BH | D8 | E2 |
|---|---|---|---|---|---|---|
| Original | 32% | 100% | 71% | 55% | 69% | 57% |
| Stain-normalised | 21% | 99% | 68% | 58% | 54% | 53% |

**What it shows.**
- **Yes, strongly.** The probe names the hospital of 89% of patients, against 1 in 6 by chance, and about 64% of a tile's top 10 matches come from its own hospital, against 16% expected.
- **A8 stands apart, most likely through how it was scanned.** Its tiles match other A8 tiles 99.8% of the time. The slide headers ([`scripts/23_slide_metadata.py`](scripts/23_slide_metadata.py), [`results/tcga_slide_metadata.json`](results/tcga_slide_metadata.json)) show A8 as the only site with no ScanScope ID, and with an inconsistent "20x" at 0.2325 µm/px (20x is normally about 0.5). If that pixel size is wrong, A8's tiles were cut at a different zoom from everyone else's. Likely, not proven.
- **Colour is only a small part of it.** Macenko stain normalisation ([`scripts/24_stain_normalize_tcga.py`](scripts/24_stain_normalize_tcga.py)) maps every slide to the same H&E colours. It lowers the per-tile probe by 4 to 9 points and the search by 5 to 6. Most of the signal survives.
- **Different scanner models aren't needed to produce it.** AR, D8 and E2 were all scanned on the same machine (SS1552CNTLR), and the model still tells them apart almost perfectly. Three classes is an easier test than six, so this doesn't mean the effect is larger there, only that it doesn't come from the scanner model.
- **"Hospital" also means "scanning batch".** Each site's slides were scanned together: E2 on 15–16 April 2011, D8 on 29–30 September 2011, AR in September 2012 and August 2013. Focus, lamp and calibration can drift between sessions even on one machine. This data can't separate the lab from the scanning day.
- **A2 and BH are mostly confused with each other.** They share a scanner family (SS1436), which fits, but the sample is too small to say more.

**Limitations.**
- 12 patients per hospital, 6 hospitals, one cancer type. The probe was not tuned (C=1).
- A high score says the hospitals *can* be told apart, not *why*. Staining protocol, section thickness, slide age, scanning session and patient mix all differ by site at once.
- With patient-grouped folds, a fold's held-out hospital is slightly under-represented in training. This pulls scores down a little: the shuffled-label runs land below 1/sites (15.4% against 16.7% for six sites, 15.7% against 20% for five). The real scores are therefore slightly conservative.
- For a search tool, the practical warning holds whatever the cause: without a correction, "similar slides" will lean towards slides from the same hospital and the same scanning batch.

Full numbers and confusion matrices: `results/site_bias*.json`.

## Layout

```
src/prss/reports/   parser, field helpers, criteria (ported from the hackathon)
src/prss/slides/    embeddings, linear probe, similarity (Track 2)
scripts/            numbered steps, run in order
tests/              unit tests for the helpers (pytest)
results/            small committed result files
data/               downloads and intermediate files (git-ignored; scripts recreate it)
app/                Streamlit demo (Track 3); app/data/ holds its small committed data bundle
```

## Run the demo (Track 3)

The app never runs a model or reads `data/`: it reads a small bundle in `app/data/`, committed to git
(licences in [`app/data/README.md`](app/data/README.md)). Build or refresh the bundle after Track 1:

```bash
python scripts/30_build_app_bundle.py --part reports   # needs data/interim from scripts 01 and 02
python scripts/30_build_app_bundle.py --part pannuke   # needs scripts 10 and 11 (PanNuke embeddings)
python scripts/30_build_app_bundle.py --part tcga      # needs scripts 21, 24 and 11 --dataset tcga / tcga_norm
pip install -r app/requirements.txt
streamlit run app/streamlit_app.py                     # http://localhost:8501
```

Or in a container, for a VPS or any container host:

```bash
docker build -t prss-demo . && docker run -p 8501:8501 prss-demo
```

On [Streamlit Community Cloud](https://share.streamlit.io): New app, this repository, branch `main`,
main file `app/streamlit_app.py`. It reads `app/requirements.txt` on its own.

## Run Track 1

```bash
conda env create -f environment.yml && conda activate prss
pytest -q                                   # helpers behave as expected
# download TCGA-Reports from Mendeley into data/raw/ (see DATA_SOURCES.md)
python scripts/01_load_reports.py
python scripts/02_get_gdc_clinical.py
python scripts/03_baseline_coverage.py      # how much does the parser find on real reports?
python scripts/04_score_tnm.py              # T and N accuracy against GDC labels; warns if worse than committed results
python scripts/05_score_criteria.py         # trial criteria: report text vs GDC labels, precision/recall/F1
```

## Run Track 2 (slides, baseline)

Needs a CUDA GPU for step 11 only (tested target: RTX 2080 Ti, 11 GB). Steps 12 and 13 run on the CPU in seconds.

```bash
pip install -e ".[slides]"                  # torch, timm, huggingface_hub
python -c "import torch; print(torch.cuda.is_available())"   # must print True for step 11
# accept the terms at https://huggingface.co/bioptimus/H-optimus-0, then:
hf auth login                               # paste a read token (older huggingface_hub: huggingface-cli login)
python scripts/10_get_pannuke.py            # 3 folds, about 2 GB download (resumes if cut); tiles per tissue type
python scripts/11_embed_tiles.py --smoke    # 1 minute, random tiny model: checks the pipeline
python scripts/11_embed_tiles.py            # H-optimus-0, fp16; the only GPU step
python scripts/12_organ_probe.py            # linear probe: accuracy, balanced accuracy, macro F1
python scripts/13_similar_tiles.py          # precision at 1, 5, 10 against a chance line
```

### Track 2b: can the model tell the hospital? (TCGA breast slides)

```bash
pip install -e ".[slides]"                  # now also installs openslide, to read whole slides
python scripts/20_pick_tcga_slides.py --per-site 3   # pilot: 6 hospitals x 3 patients; prints the download size
python scripts/21_tile_tcga_slides.py       # download a slide, cut 64 tissue tiles, delete it; resumable
python scripts/11_embed_tiles.py --dataset tcga
python scripts/22_site_bias.py              # site probe and search check, against shuffled-label chance
python scripts/23_slide_metadata.py         # scanner, magnification, compression per slide, read from the header only
python scripts/24_stain_normalize_tcga.py   # same tiles, one standard H&E colour balance
python scripts/11_embed_tiles.py --dataset tcga_norm
python scripts/22_site_bias.py --part tcga_norm   # how much hospital signal is left without colour?
python scripts/22_site_bias.py --exclude-sites A8 # without the one hospital on a different scanner
python scripts/22_site_bias.py --scanner SS1552CNTLR   # AR, D8, E2 on one scanner (A2 has 1 patient there and is left out): what remains is not the scanner
python scripts/22_site_bias.py --part tcga_norm --scanner SS1552CNTLR
# full run: same commands without --per-site 3 (12 patients per hospital); tiled slides are skipped
```

Check `data/interim/tcga_tiles/previews/` by eye: every sheet should show tissue, not glass or pen marks.

Data and model licences: [DATA_SOURCES.md](DATA_SOURCES.md).
