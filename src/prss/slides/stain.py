"""Stain normalisation (Macenko et al., 2009): give every slide the same H&E colour balance.

Why: hospitals stain differently. One slide is purple (strong haematoxylin), another pink
(strong eosin). If the foundation model's "hospital signal" is mostly this colour, it should
largely disappear once every slide is mapped to one reference colour balance.

The idea in four steps, per slide:
1. Light absorbed by a stain adds up in "optical density" (OD = -log(intensity)), not in RGB.
   So we convert pixels to OD, where each pixel is a mix of two stain colour vectors (H and E).
2. Find those two vectors for this slide: the OD pixels lie roughly on a plane; the two
   extreme directions in that plane are the pure stains.
3. Express every pixel as "how much H, how much E" (its stain concentrations).
4. Rebuild the pixel with the REFERENCE stain vectors and the concentrations rescaled to the
   reference range. Same tissue, same amounts of stain, standard colours.

Estimated per slide (from all its tiles together), because one tile may hold too little of one
stain to find its vector reliably.
"""
import numpy as np

# Reference stain vectors (columns: haematoxylin, eosin) and their typical maximum
# concentrations: the values used in common Macenko implementations.
HE_REF = np.array([[0.5626, 0.2159], [0.7201, 0.8012], [0.4062, 0.5581]])
MAX_C_REF = np.array([1.9705, 1.0308])
IO = 240          # intensity of the background light (glass)


def _od(pixels):
    return -np.log((pixels.reshape(-1, 3).astype(np.float64) + 1) / IO)


def stain_params(pixels, alpha=1, beta=0.15):
    """(stain vectors 3x2 with H first, 99th-percentile concentrations) for a set of RGB pixels."""
    od = _od(pixels)
    od = od[(od > beta).all(axis=1)]                     # drop near-white pixels (glass)
    if len(od) < 100:
        raise ValueError("too little stained tissue to estimate the stains")
    _, vecs = np.linalg.eigh(np.cov(od.T))
    plane = vecs[:, 1:3]                                 # the two directions with most variance
    proj = od @ plane
    phi = np.arctan2(proj[:, 1], proj[:, 0])
    lo, hi = np.percentile(phi, alpha), np.percentile(phi, 100 - alpha)
    v1 = plane @ np.array([np.cos(lo), np.sin(lo)])
    v2 = plane @ np.array([np.cos(hi), np.sin(hi)])
    he = np.stack([v1, v2], axis=1) if v1[0] > v2[0] else np.stack([v2, v1], axis=1)  # H has more red absorption
    he = he * np.sign(he.sum(axis=0))                    # stain vectors point to positive OD
    conc = np.linalg.lstsq(he, od.T, rcond=None)[0]
    return he, np.percentile(conc, 99, axis=1)


def normalize(img, he, max_c):
    """Map one RGB uint8 image to the reference colours, given its slide's stain parameters."""
    h, w, _ = img.shape
    conc = np.linalg.lstsq(he, _od(img).T, rcond=None)[0]
    conc *= (MAX_C_REF / np.maximum(max_c, 1e-6))[:, None]
    out = IO * np.exp(-HE_REF @ conc)
    return np.clip(out.T.reshape(h, w, 3), 0, 255).astype(np.uint8)
