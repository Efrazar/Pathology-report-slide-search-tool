"""Step 24 (Track 2b): the same TCGA tiles with every slide mapped to one standard H&E colour balance.

The pilot's preview sheets showed hospital A8 purple (strong haematoxylin) and A2 pink (strong
eosin). This step removes that colour difference (Macenko stain normalisation, see
src/prss/slides/stain.py), so we can ask: how much of the hospital signal was just colour?

Stain vectors are estimated per slide from all its tiles together, then every tile of that
slide is mapped to the reference colours. Nothing is downloaded: it works on the tiles that
script 21 already saved.

Then:
    python scripts/11_embed_tiles.py --dataset tcga_norm
    python scripts/22_site_bias.py --part tcga_norm
and compare with the un-normalised run (results/site_bias.json).

Output: data/interim/tcga_tiles_norm/images.npy, meta.csv (same rows as before), and preview
sheets in data/interim/tcga_tiles_norm/previews/ to check by eye that colours now match.
"""
import shutil

import numpy as np
import pandas as pd
from PIL import Image

from prss.slides.data import TCGA_TILES, TCGA_TILES_NORM
from prss.slides.stain import normalize, stain_params

images = np.load(TCGA_TILES / "images.npy", mmap_mode="r")
meta = pd.read_csv(TCGA_TILES / "meta.csv", dtype=str)
out = np.empty(images.shape, dtype=np.uint8)
(TCGA_TILES_NORM / "previews").mkdir(parents=True, exist_ok=True)

print(f"{'patient':<14}{'site':<6}{'H vector (R,G,B)':<24}{'E vector (R,G,B)':<24}")
for pt, rows in meta.groupby("patient", sort=False).groups.items():
    idx = np.asarray(rows)
    tiles = np.asarray(images[idx])
    he, max_c = stain_params(tiles)
    for i, t in zip(idx, tiles):
        out[i] = normalize(t, he, max_c)
    site = meta.site[idx[0]]
    print(f"{pt:<14}{site:<6}{str(np.round(he[:, 0], 2)):<24}{str(np.round(he[:, 1], 2)):<24}")
    sheet = Image.new("RGB", (8 * 112, -(-len(idx) // 8) * 112), "white")
    for j, i in enumerate(idx):
        sheet.paste(Image.fromarray(out[i]).resize((112, 112)), ((j % 8) * 112, (j // 8) * 112))
    sheet.save(TCGA_TILES_NORM / "previews" / f"{site}_{pt}.jpg", quality=85)

np.save(TCGA_TILES_NORM / "images.npy", out)
shutil.copy(TCGA_TILES / "meta.csv", TCGA_TILES_NORM / "meta.csv")
print(f"\nsaved {len(out)} normalised tiles to {TCGA_TILES_NORM}")
print("The printed stain vectors are each slide's ORIGINAL colours: compare sites to see how much they differed.")
