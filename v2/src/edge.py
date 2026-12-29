"""Locate image landmarks in source plates for the camera and measure the encoded film.
Only computes numbers. All photography, lighting, geometry and titling are rendered on Metal.
"""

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
