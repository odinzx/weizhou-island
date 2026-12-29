"""Decoder-side tests for the two deliverables, not a restatement of the EDL.
Run .venv/bin/python v2/src/check.py [release-directory]. Local files only.
"""

import csv
import hashlib
import json
import re
import subprocess as sp
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from edge import ROOT, crest
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks, stft

release = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT.parent / "交付/V2"
report = ROOT / "report" if release == ROOT.parent / "交付/V2" else release / "checks"
report.mkdir(parents=True, exist_ok=True)
main = release / "涠洲岛.mp4"
clean = release / "涠洲岛-无字版.mp4"
ed = json.loads((ROOT / "edit.json").read_text())
cuts = [s["start"] for s in ed]
assert len(cuts) == 36 and cuts[0] == 0 and ed[-1]["end"] == 576


def probe(p):
    meta = json.loads(
        sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(p)])
    )
    assert len(meta["streams"]) == 2
    v, a = meta["streams"]
    assert (
        v["codec_name"],
        v["width"],
        v["height"],
        v["avg_frame_rate"],
        v["pix_fmt"],
        v["sample_aspect_ratio"],
    ) == ("h264", 1920, 1080, "24/1", "yuv420p", "1:1")
    assert (a["codec_name"], int(a["sample_rate"]), a["channels"]) == ("aac", 48000, 2)
    assert v["color_primaries"] == v["color_transfer"] == v["color_space"] == "bt709"
    assert v["color_range"] == "tv"
    for st in (v, a):
        assert float(st["duration"]) == 24.0 and float(st["start_time"]) == 0.0
    blob = p.read_bytes()
    assert 0 < blob.index(b"moov") < blob.index(b"mdat")
    assert b"nclx\x00\x01\x00\x01\x00\x01" in blob[:4096]
    timing = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v",
                "-show_frames",
                "-show_entries",
                "frame=key_frame,best_effort_timestamp_time",
                "-of",
                "json",
                str(p),
            ]
        )
    )
    frames = timing["frames"]
    assert len(frames) == 576
    err = max(abs(float(f["best_effort_timestamp_time"]) - i / 24) for i, f in enumerate(frames))
    assert err < 1.1e-6
    ids = [i for i, f in enumerate(frames) if f["key_frame"]]
    assert ids == cuts, (ids, cuts)
    track = sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-nostdin",
            "-i",
            str(p),
            "-map",
            "0:a:0",
            "-c",
            "copy",
            "-f",
            "adts",
            "-",
        ]
    )
    print(p.name, "576 PTS, 36 IDRs, Rec.709, stereo AAC and faststart verified")
    return {
        "path": p.name,
        "bytes": len(blob),
        "sha256": hashlib.sha256(blob).hexdigest(),
        "frames": len(frames),
        "fps": 24,
        "format": "1920x1080 / YUV420p / H.264 High 4.1 / Rec.709",
        "audio": "AAC-LC stereo 48 kHz",
        "audio_sha256": hashlib.sha256(track).hexdigest(),
        "seconds": 24,
        "intra": ids,
    }


def midpoint(s):
    return (s["start"] + s["end"]) // 2


sampled = {i: s for s in ed for i in [s["start"], midpoint(s), s["end"] - 1]}


def decode(path, arc=False):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-i",
        str(path),
        "-an",
        "-vf",
        "scale=800:450:flags=area:in_color_matrix=bt709,format=bgr24",
        "-f",
        "rawvideo",
        "-",
    ]
    proc = sp.Popen(cmd, stdout=sp.PIPE)
    imgs = []
    matches = []
    lumas = []
    borders = []
    for k in range(576):
        data = proc.stdout.read(800 * 450 * 3)
        assert len(data) == 800 * 450 * 3, k
        bgr = np.frombuffer(data, dtype="u1").reshape(450, 800, 3)
        if k in sampled and arc:
            s = sampled[k]
            z = s["pin"][k - s["start"]][3]
            guide = (0.5, 0.505, s["bend"] / z)
            fit, confidence = crest(bgr, guide, span=0.27 if s["id"] == 20 else 0.58, slide=0.026)
            matches.append(
                {
                    "id": s["id"],
                    "k": k,
                    "y": fit[1],
                    "err": round((fit[1] - 0.505) * 1080, 2),
                    "support": confidence,
                }
            )
        # Analyse only. Output pictures are always extracted by FFmpeg.
        frame = cv.resize(bgr, (320, 180), interpolation=cv.INTER_AREA)
        imgs.append(frame)
        lumas.append(float(cv.cvtColor(frame, cv.COLOR_BGR2GRAY).mean()))
        borders.append(min(bgr[:3].mean(), bgr[-3:].mean(), bgr[:, :3].mean(), bgr[:, -3:].mean()))
    assert not proc.stdout.read(1) and not proc.wait()
    arr = np.stack(imgs)
    diffs = np.asarray([cv.absdiff(a, b).mean() for a, b in zip(arr[:-1], arr[1:])])
    found = sorted((np.argsort(diffs)[-35:] + 1).tolist())
    assert found == cuts[1:], (found, cuts)
    assert min(lumas) > 5 and max(lumas) < 248
    interior = np.delete(diffs, np.array(found) - 1)
    min_cut = float(diffs[np.array(found) - 1].min())
    print(
        path.name,
        "cuts",
        len(found),
        "weakest cut",
        round(min_cut, 2),
        "strongest within shots",
        round(interior.max(), 2),
        "luma",
        round(min(lumas), 1),
        round(max(lumas), 1),
    )
    tests = {
        "cut_frames": found,
        "min_cut_change": round(min_cut, 3),
        "max_other_change": round(float(interior.max()), 3),
        "luma_range": [round(min(lumas), 3), round(max(lumas), 3)],
        "dimmest_border": round(float(min(borders)), 3),
    }
    return arr, tests, matches


def audio(path):
    decoded = sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-nostdin",
            "-i",
            str(path),
            "-vn",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-f",
            "f32le",
            "-",
        ]
    )
    wav = np.frombuffer(decoded, dtype="<f4").reshape(-1, 2)
    assert abs(len(wav) - 48000 * 24) <= 1024
    assert np.max(np.abs(wav)) < 1.0 and np.isfinite(wav).all()
    result = sp.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostdin",
            "-i",
            str(path),
            "-vn",
            "-af",
            "loudnorm=I=-15:TP=-1.5:LRA=10:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    level = json.loads(re.search(r"\{[^{}]+\}", result.stderr.decode()).group(0))
    lufs, tp, lra = [float(level["input_" + name]) for name in ("i", "tp", "lra")]
    assert -16.0 < lufs < -14 and tp < -1.0
    f, t, v = stft(wav.mean(1), 48000, nperseg=1536, noverlap=1440, nfft=2048)
    z = np.log1p(abs(v[3:670]) * 330)
    field = gaussian_filter1d(np.maximum(0, z[:, 3:] - z[:, :-3]).mean(axis=0), 1.4)
    idx = find_peaks(field, distance=32, prominence=0.009)[0]
    peaks = t[idx + 2]
    dt = []
    for i in cuts[1:]:
        delta = peaks - i / 24.0
        dt.append(round(float(delta[np.argmin(abs(delta))]) * 1000, 2))
    print("Print", lufs, "LUFS", tp, "dBTP", lra, "LRA. Nearest sound transients, ms:", dt)
    return {
        "LUFS_I": lufs,
        "peak_dBTP": tp,
        "LRA": lra,
        "closest_onset_ms": dt,
        "median_abs_ms": float(np.median(abs(np.array(dt)))),
        "max_abs_ms": float(np.max(abs(np.array(dt)))),
    }


def run():
    m = probe(main)
    n = probe(clean)
    assert m["audio_sha256"] == n["audio_sha256"]
    v, m["images"], _ = decode(main)
    b, n["images"], a = decode(clean, True)
    # Identical picture up to the first text; the moving title region then differs.
    dist = np.array([cv.absdiff(x, y)[40:90, 112:208].mean() for x, y in zip(v, b)])
    assert np.max(dist[:288]) < 1.1
    assert np.min(dist[288:]) > 0.49
    print("title layer", dist[:288].max(), dist[288:].min(), dist[288:].max())
    m["mix"] = audio(main)
    rows = []
    for i, s in enumerate(ed):
        seq = a[3 * i : 3 * i + 3]
        assert len(seq) == 3 and all(e["id"] == s["id"] for e in seq)
        rows.append(
            [
                s["id"],
                s["name"],
                s["start"],
                s["end"] - 1,
                *[e["err"] for e in seq],
                *[e["support"] for e in seq],
                (m["mix"]["closest_onset_ms"][i - 1] if i else ""),
            ]
        )
    with (report / "抽检.csv").open("w", encoding="utf-8-sig") as fp:
        w = csv.writer(fp)
        w.writerow(
            [
                "镜号",
                "内容",
                "首帧",
                "末帧",
                "拟合偏差 首帧 px",
                "中帧 px",
                "末帧 px",
                "采样覆盖 首",
                "中",
                "末",
                "切入点对最近瞬态 ms",
            ]
        )
        w.writerows(rows)
    d = np.asarray([e["err"] for e in a])
    stats = {
        "n": len(a),
        "median_abs_px": round(float(np.median(abs(d))), 2),
        "p90_abs_px": round(float(np.percentile(abs(d), 90)), 2),
        "max_abs_px": round(float(max(abs(d))), 2),
    }
    print(
        "Broad central contour on the clean plate is approximate, signed down is positive.", stats
    )
    for row in rows:
        if max(abs(np.array(row[4:7]))) >= 11:
            print(row[:7])
    for name, dim in [("封面", (1080, 1920)), ("36镜", (1640, 2900))]:
        im = cv.imread(str(release / f"涠洲岛-{name}.jpg"))
        assert im is not None and im.shape[:2] == dim, (name, im.shape)
    manifest = [
        release / f
        for f in ["涠洲岛.mp4", "涠洲岛-无字版.mp4", "涠洲岛-封面.jpg", "涠洲岛-36镜.jpg"]
    ]
    (report / "SHA256SUMS").write_text(
        "".join(hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name + "\n" for f in manifest)
    )
    (report / "readback.json").write_text(
        json.dumps(
            {"film": m, "clean": n, "contour_estimates": stats}, ensure_ascii=False, indent=2
        )
        + "\n"
    )


if __name__ == "__main__":
    run()
