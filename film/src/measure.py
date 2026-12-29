"""Locate image landmarks in source plates for the camera and measure the encoded film.
Only computes numbers. All photography, lighting, geometry and titling are rendered on Metal.
"""

import json
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.ndimage import maximum_filter1d
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parent.parent


def crest(src, guide, span=0.9, slide=0.055):
    """Fit the long upper contour to hand-picked coverage. Search only the likely band,
    balance color and luminance gradients, and discard short/isolated texture changes.
    Coordinates are fractions of width and height. Drop is measured half a frame away.
    """
    x0, y0, bend = guide
    h, w = 450, 800
    lab = cv.cvtColor(
        cv.resize(src, (w, h), interpolation=cv.INTER_AREA).astype("f") / 255, cv.COLOR_BGR2Lab
    )

    # Broad edges have more weight than any single pixel.
    def field(radius):
        f = cv.GaussianBlur(lab, (0, 0), radius)
        dy = cv.Sobel(f, cv.CV_32F, 0, 1, ksize=3)
        return np.sqrt((dy**2).sum(axis=2))

    ed = field(1.2) + field(3.7) * 2.2
    cols = np.arange(int(w * (0.5 - span * 0.5)), int(w * (0.5 + span * 0.5)), 4)
    traces = ed[:, cols]
    x = (cols + 0.5) / w
    # Find separated local edge maxima per column in a corridor.
    valid = (traces == maximum_filter1d(traces, 7, axis=0)) & (traces > 6)
    row, col = np.nonzero(valid)
    y = (row + 0.5) / h
    weight = np.minimum(traces[row, col], np.percentile(traces, 99.35, axis=0)[col] * 1.12)
    weight = np.sqrt(np.maximum(1, weight))
    weight /= np.maximum(5, np.sqrt(np.percentile(traces, 99.3, axis=0)[col]))

    def line(p, x):
        return p[1] + 4 * p[2] * (x - p[0]) ** 2

    p = np.asarray(guide, dtype=float)
    good = 0
    low = [x0 - slide, y0 - 0.047, max(0.018, bend - 0.115)]
    hi = [x0 + slide, y0 + 0.047, bend + 0.115]
    for width in [0.036, 0.028, 0.022, 0.016, 0.012, 0.008, 0.006]:
        residual = y - line(p, x[col])
        bias = y - line(guide, x[col])
        closeness = weight * np.exp(-0.5 * (residual / width) ** 2 - 0.5 * (bias / 0.06) ** 2)
        score = np.full_like(traces, 0)
        score[row, col] = closeness
        best = np.argmax(score, axis=0)
        strength = score[best, np.arange(len(x))]
        mask = strength > 0.13
        good = int(mask.sum())
        if good < 20:
            break

        def err(z, mask=mask, best=best, strength=strength):
            d = (line(z, x[mask]) - (best[mask] + 0.5) / h) * strength[mask]
            regularize = (z - np.array(guide)) * np.array([0.48, 0.58, 0.25])
            return np.r_[d, regularize]

        p = least_squares(err, p, bounds=(low, hi), loss="soft_l1", f_scale=width * 0.5).x
    return [round(float(c), 5) for c in p], round(good / len(x), 3)


# Estimates from the contact prints, before correction & re-framing.
guides = {
    1: (0.53, 0.535, 0.06),
    2: (0.50, 0.499, 0.12),
    3: (0.50, 0.414, 0.134),
    4: (0.5, 0.502, 0.2),
    5: (0.5, 0.495, 0.11),
    6: (0.478, 0.56, 0.155),
    7: (0.5, 0.405, 0.189),
    8: (0.50, 0.40, 0.26),
    9: (0.5, 0.318, 0.36),
    10: (0.5, 0.682, 0.146),
    11: (0.50, 0.505, 0.145),
    12: (0.48, 0.49, 0.15),
    13: (0.5, 0.445, 0.19),
    14: (0.5, 0.502, 0.13),
    15: (0.5, 0.44, 0.17),
    16: (0.5, 0.359, 0.118),
    17: (0.49, 0.389, 0.18),
    19: (0.5, 0.406, 0.2),
    20: (0.5, 0.513, 0.09),
    21: (0.5, 0.297, 0.31),
    22: (0.5, 0.32, 0.29),
    23: (0.50, 0.35, 0.26),
    24: (0.5, 0.50, 0.113),
    25: (0.5, 0.396, 0.15),
    27: (0.5, 0.422, 0.27),
    28: (0.5, 0.492, 0.28),
    29: (0.5, 0.356, 0.29),
    30: (0.5, 0.43, 0.26),
    31: (0.5, 0.305, 0.3),
    32: (0.5, 0.48, 0.22),
    33: (0.5, 0.48, 0.17),
    34: (0.5, 0.42, 0.18),
    35: (0.5, 0.35, 0.25),
    36: (0.5, 0.433, 0.13),
}
alt = {
    "20_tide": (0.494, 0.345, 0.348),
    "24_silver": (0.498, 0.505, 0.10),
    "30_canopy": (0.492, 0.446, 0.218),
    "10_bronze": (0.493, 0.541, 0.094),
    "12_frond": (0.479, 0.49, 0.15),
    "05_surfacing": (0.49, 0.521, 0.109),
    "06_print": (0.48, 0.505, 0.15),
    "10_clapper": (0.488, 0.538, 0.093),
    "11_chapel": (0.45, 0.52, 0.157),
    "28_pad": (0.496, 0.475, 0.31),
    "33_moon": (0.498, 0.40, 0.2),
    "21_shell": (0.49, 0.267, 0.35),
    "36_mirror": (0.535, 0.585, 0.067),
    "36_stillwater": (0.536, 0.584, 0.064),
    "23_bay": (0.498, 0.423, 0.124),
    "16_cliff": (0.52, 0.523, 0.10),
    "15_feast": (0.50, 0.48, 0.21),
}
if __name__ == "__main__":
    files = sorted((ROOT / "plates").glob("[0-9][0-9]_*.png"))
    arc = {}
    for f in files:
        i = int(f.stem[:2])
        if i not in guides:
            continue
        src = cv.imread(str(f))
        b = alt.get(f.stem, guides[i])
        p, s = crest(src, b, span=0.72 if i in (9, 5, 11, 17, 21, 23, 35, 29) else 0.93)
        cover = max(0.5 / min(p[0], 1 - p[0]), 0.505 / p[1], 0.495 / (1 - p[1]))
        print(
            f"{f.stem:15s}  {p[0]:.4f}   {p[1]:.4f}   {p[2]:.4f}  {s:.2f}    min crop {cover:.3f}"
        )
        arc[f.stem] = {"control": b, "measured": p, "support": s, "minScale": round(cover, 4)}
    (ROOT / "measurements.json").write_text(json.dumps(arc, indent=2))
