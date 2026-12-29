#!/usr/bin/env python3
"""Measure camera reframing in an image-to-video take. Read-only SIFT registration.
Output coordinates normalized to each image. The 2x3 matrix maps a video point
(u,v,1) to its position (x,y) on the original input still. Static textured
backgrounds work best. Low coverage and parallax require manual inspection.
"""

import argparse
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np


def pair(image, features, sift, source, rng, threshold):
    refKey, refDesc = features
    h, w = image.shape[:2]
    k, d = sift.detectAndCompute(image, None)
    entry = {"frame": rng, "matches": 0, "reliable": False}
    if d is None or len(d) < 8:
        return entry
    pairs = cv.BFMatcher().knnMatch(d, refDesc, k=2)
    matches = [
        (k[m.queryIdx].pt, refKey[m.trainIdx].pt)
        for m, n in pairs
        if m.distance < 0.75 * n.distance
    ]
    entry["matches"] = len(matches)
    if len(matches) < 8:
        return entry
    orig, ref = map(np.ascontiguousarray, np.array(matches, dtype="f").transpose(1, 0, 2))
    M, inliers = cv.estimateAffine2D(
        orig, ref, ransacReprojThreshold=threshold, maxIters=5000, confidence=0.997, refineIters=15
    )
    if M is None:
        return entry
    keep = inliers.ravel() > 0
    if not keep.any():
        return entry
    error = np.linalg.norm(orig[keep] @ M[:, :2].T + M[:, 2] - ref[keep], axis=1)
    mat = M * np.array([w, h, 1])[None, :] / np.array(source)[:, None]
    uv = orig[keep] / np.array([w, h], dtype="f")
    area = float(cv.contourArea(cv.convexHull(uv))) if len(uv) >= 3 else 0.0
    count = int(np.count_nonzero(keep))
    fraction = float(keep.mean())
    entry.update(
        inliers=count,
        inlier_fraction=round(fraction, 4),
        hull_area_fraction=round(area, 4),
        median_err_in_still_px=round(float(np.median(error)), 3),
        matrix=mat.round(7).tolist(),
        reliable=bool(
            count >= 20 and fraction >= 0.30 and area > 0.045 and np.linalg.det(mat[:, :2]) > 0
        ),
    )
    return entry


def fit(plate, movie, frames, threshold):
    cv.setNumThreads(2)
    cv.setRNGSeed(17)
    gray = cv.imread(str(plate), cv.IMREAD_GRAYSCALE)
    if gray is None:
        raise ValueError("Cannot decode still")
    source = gray.shape[1], gray.shape[0]
    sift = cv.SIFT_create(nfeatures=4500)
    feat = sift.detectAndCompute(gray, None)
    if feat[1] is None or len(feat[1]) < 8:
        raise ValueError("No useful static detail in source")
    cap = cv.VideoCapture(str(movie))
    try:
        if not cap.isOpened():
            raise ValueError("Cannot decode take")
        size = tuple(int(cap.get(x)) for x in [cv.CAP_PROP_FRAME_WIDTH, cv.CAP_PROP_FRAME_HEIGHT])
        n = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
        frames = sorted(set(frames or [0, n // 4, n // 2, n * 3 // 4, n - 1]))
        if not frames or frames[0] < 0 or frames[-1] >= n:
            raise ValueError("Frame outside take")
        items = []
        for i in frames:
            cap.set(cv.CAP_PROP_POS_FRAMES, i)
            ok, frame = cap.read()
            if not ok:
                raise ValueError(f"Cannot decode frame {i}")
            item = pair(cv.cvtColor(frame, cv.COLOR_BGR2GRAY), feat, sift, source, i, threshold)
            items.append(item)
    finally:
        cap.release()
    data = {
        "plate": plate.name,
        "movie": movie.name,
        "plate_size": source,
        "video_size": size,
        "maps": "normalized video (u,v,1) to normalized input still (x,y)",
        "samples": items,
    }
    mats = np.array([i["matrix"] for i in items if i["reliable"]])
    if len(mats):
        mid = np.median(mats, axis=0)
        # At the corners even a small rotation or scale change becomes visible.
        pt = np.array([[0, 0, 1], [0, 1, 1], [1, 0, 1], [1, 1, 1]], dtype="f").T
        drift = np.linalg.norm((mats - mid) @ pt * np.array(source)[None, :, None], axis=1)
        data.update(
            median_matrix=mid.round(7).tolist(),
            max_corner_drift_px=round(float(drift.max()), 2),
            reliable_samples=len(mats),
        )
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image", type=Path)
    p.add_argument("take", type=Path)
    p.add_argument("--frames", nargs="+", type=int, help="视频源帧，从 0 开始")
    p.add_argument("--threshold", type=float, default=4.0, help="RANSAC 容许的底图像素误差")
    p.add_argument("--out", type=Path, help="只写分析 JSON，不生成或改写画面")
    a = p.parse_args()
    data = fit(a.image, a.take, a.frames, a.threshold)
    if a.out:
        if a.out.suffix.lower() != ".json":
            p.error("Output file must end in .json")
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    if not data.get("reliable_samples"):
        print("未找到覆盖充分的匹配，请直接对比首尾帧。", file=sys.stderr)
        return 2
    if a.out:
        print(
            "通过筛选的样本数",
            data["reliable_samples"],
            "相对中位数的最大角点位移",
            data["max_corner_drift_px"],
            "px",
            data["median_matrix"],
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
