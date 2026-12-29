"""Position checks for the sun, dorsal fin and hat at the actual delivery size.
Analysis only. These small ROIs and thresholds are specific to the film.
"""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parents[1]
delivery = Path(sys.argv[1]) if len(sys.argv) > 1 else root.parent / "交付/V2"
ed = json.loads((root / "edit.json").read_text())


def measure(n, fr):
    h, w = fr.shape[:2]
    if n == 1:
        # x halfway between the two tangents, averaged over the same height interval.
        b = fr[int(0.22 * h) : int(0.30 * h), :, 2] > 211
        return np.mean((np.argmax(b, 1) + (w - 1 - np.argmax(b[:, ::-1], 1))) / 2.0)
    if n == 5:
        x0 = int(0.659 * w)
        band = cv.cvtColor(
            fr[int(0.307 * h) : int(0.556 * h), x0 : int(0.964 * w)], cv.COLOR_BGR2GRAY
        )
        m = band < 127
        top = np.flatnonzero(m.sum(1) > 4)[0]
        return x0 + np.where(m[top : top + 6])[1].mean()
    if n == 36:
        x0 = int(0.66 * w)
        mask = (
            cv.cvtColor(fr[int(0.26 * h) : int(0.50 * h), x0 : int(0.94 * w)], cv.COLOR_BGR2GRAY)
            < 103
        )
        top = np.flatnonzero(mask.sum(1) > w * 0.0025)[0]
        return x0 + np.where(mask[top + int(h * 0.006) : top + int(h * 0.027)])[1].mean()


def main():
    report = {}
    cap = cv.VideoCapture(str(delivery / "涠洲岛.mp4"))
    for n, desc in [(1, "日轮"), (5, "背鳍"), (36, "斗笠")]:
        s = ed[n - 1]
        cap.set(cv.CAP_PROP_POS_FRAMES, s["start"])
        xs = []
        for i in range(s["start"], s["end"]):
            ok, f = cap.read()
            assert ok
            xs.append(measure(n, f))
        diff = np.diff(xs)
        r = {
            "shot": n,
            "target": desc,
            "first_last_x": np.round([xs[0], xs[-1]], 3).tolist(),
            "median_signed_dx": round(float(np.median(diff)), 3),
            "median_dx_groups": np.round([np.median(diff[j::4]) for j in range(4)], 3).tolist(),
            "largest_step": round(float(abs(diff).max()), 3),
        }
        print(r)
        report[s["src"]] = dict(**r, x=np.round(xs, 3).tolist())
    cap.release()
    (root / "report/targets.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n"
    )


if __name__ == "__main__":
    main()
