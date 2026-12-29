"""Measure a local short film or an individual take. No network, accounts or media writes.

python inspect_film.py CUT.mp4 --edl edit.json --sound --out check
python inspect_film.py TAKE.mp4 --single --out motion
python inspect_film.py REF.mp4 --cuts 35 --out reference

EDL can be [0,27,48,...] in frames (an exclusive end is optional) or a list of
{"start":0,"end":27,"name":"..."} records. Frame zero is the first displayed frame.
Intervals are left closed. Cuts are always tested against decoded pictures.
"""

import argparse
import csv
import json
import re
import subprocess as sp
from fractions import Fraction
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks, stft


def probe(src):
    p = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_frames",
            "-show_streams",
            "-show_entries",
            "stream=width,height,avg_frame_rate,duration,color_space,color_transfer,color_primaries,pix_fmt,codec_name,start_time:frame=best_effort_timestamp_time,key_frame",
            "-of",
            "json",
            str(src),
        ]
    )
    m = json.loads(p)
    if not m.get("streams") or not m.get("frames"):
        raise ValueError("没有可解码的视频流")
    return m["streams"][0], m["frames"]


def readvideo(src, n, colorspace):
    # Downscale for measurement only, holding the longer dimension at 480px.
    w, h = n
    src_mtx = ":in_color_matrix=bt709" if colorspace == "bt709" else ""
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-nostdin",
        "-noautorotate",
        "-i",
        str(src),
        "-map",
        "0:v:0",
        "-an",
        "-sn",
        "-vf",
        f"scale={w}:{h}:flags=area{src_mtx},format=bgr24",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    cv.setNumThreads(2)
    engine = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
    bytesper = w * h * 3
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        old, prev = None, None
        while True:
            blob = proc.stdout.read(bytesper)
            if not blob:
                break
            if len(blob) != bytesper:
                raise ValueError("视频帧不完整")
            image = np.frombuffer(blob, dtype="u1").reshape(h, w, 3)
            gray = cv.cvtColor(image, cv.COLOR_BGR2GRAY)
            big, L = 0, 0
            if old is not None:
                L = float(cv.absdiff(old, image).mean())
                flow = engine.calc(prev, gray, None)
                shift = np.hypot(flow[:, :, 0], flow[:, :, 1]).ravel()
                m = max(1, len(shift) // 10)
                big = float(np.partition(shift, -m)[-m:].mean())
            lab = cv.cvtColor(image[::3, ::3].astype("f") / 255.0, cv.COLOR_BGR2Lab)
            yield dict(
                delta=L,
                step=big,
                L=float(lab[:, :, 0].mean()),
                C=float(np.hypot(lab[:, :, 1], lab[:, :, 2]).mean()),
                topL=float(lab[: max(1, len(lab) * 2 // 5), :, 0].mean()),
                black=float((gray < 5).mean()),
                white=float((gray > 250).mean()),
            )
            prev = gray
            old = image
        if proc.wait():
            raise ValueError("FFmpeg 解码失败")


def rounded(v):
    return round(float(v), 4)


def phase_test(vals, offset=1):
    # Local median-like normalization. The step label refers to the ARRIVING frame.
    seq = np.array(vals, float)
    if not len(seq):
        return {"p50": 0.0, "p90": 0.0, "phase4": None, "flag": False}
    result = {
        "p50": rounded(np.median(seq)),
        "p90": rounded(np.percentile(seq, 90)),
        "phase4": None,
        "flag": False,
    }
    if len(seq) < 16:
        return result
    mean = np.convolve(seq, np.ones(5), "same") / np.convolve(np.ones_like(seq), np.ones(5), "same")
    samples = np.where(mean > 0.08)[0]
    buckets = [
        seq[samples[(samples + offset) % 4 == p]] / mean[samples[(samples + offset) % 4 == p]]
        for p in range(4)
    ]
    if min(map(len, buckets)) < 3:
        return result
    med = [rounded(np.median(z)) for z in buckets]
    result.update(
        phase4=med,
        flag=max(med) > 1.35,
        arrival_phase=int(np.argmax(med)),
        departure_phase=(int(np.argmax(med)) - 1) % 4,
    )
    return result


def audio(src, pts0):
    meta = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=sample_rate,channels,start_time:format=duration",
                "-of",
                "json",
                str(src),
            ]
        )
    )
    if not meta.get("streams"):
        return {"present": False}, []
    a = meta["streams"][0]
    r = 24000
    raw = sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-nostdin",
            "-i",
            str(src),
            "-vn",
            "-map",
            "0:a:0",
            "-ac",
            "1",
            "-ar",
            str(r),
            "-f",
            "f32le",
            "-",
        ]
    )
    y = np.frombuffer(raw, dtype="<f4")
    arg = [
        "ffmpeg",
        "-hide_banner",
        "-nostdin",
        "-i",
        str(src),
        "-vn",
        "-map",
        "0:a:0",
        "-af",
        "loudnorm=I=-15:TP=-1.5:LRA=10:print_format=json",
        "-f",
        "null",
        "-",
    ]
    level = json.loads(
        re.findall(r"\{[^{}]+\}", sp.run(arg, capture_output=True, check=True).stderr.decode())[-1]
    )
    info = {
        "present": True,
        "source": a,
        **{k: level[k] for k in ("input_i", "input_tp", "input_lra")},
    }
    if len(y) < 768:
        return info, []
    f, t, z = stft(y, r, nperseg=768, noverlap=720, nfft=1024)
    log = np.log1p(abs(z[3:438]) * 330)
    flux = gaussian_filter1d(np.maximum(0, log[:, 3:] - log[:, :-3]).mean(axis=0), 1.4)
    peaks = find_peaks(flux, distance=32, prominence=0.012)[0]
    return info, t[peaks + 2] + float(a.get("start_time", 0)) - pts0


def choose(d, edl=None, cuts=None, single=False):
    n = len(d)
    if single:
        return [0, n], [], [], []
    names = []
    if edl is not None:
        inp = json.loads(Path(edl).read_text(encoding="utf-8-sig"))
        if isinstance(inp, dict):
            inp = inp.get("shots", inp.get("cuts"))
        if not isinstance(inp, list) or not inp:
            raise ValueError("分镜表应为非空列表")
        if isinstance(inp[0], dict):
            expected = [int(x["start"]) for x in inp] + [n]
            for x, end in zip(inp, expected[1:]):
                if "end" in x and x["end"] != end:
                    raise ValueError(f"分镜出点与下一镜入点不一致 {x}")
                names.append(x.get("name", ""))
        else:
            expected = [int(x) for x in inp]
            if expected[-1] != n:
                expected.append(n)
        if expected[0] != 0 or any(a >= b for a, b in zip(expected, expected[1:])):
            raise ValueError("起始帧应从 0 递增到视频总帧数")
        cuts = len(expected) - 2
    else:
        expected = None
    if cuts is not None:
        if not 0 <= cuts < n:
            raise ValueError("切点数必须小于总帧数")
        picks = sorted((np.argsort(-d[1:])[:cuts] + 1).tolist())
    elif n < 2:
        picks = []
    else:
        base = float(np.median(d[1:]))
        dev = float(np.median(abs(d[1:] - base)))
        picks = [int(i) for i in np.flatnonzero(d > max(20.0, base + 12 * max(1.0, dev)))]
    edges = [0, *picks, n]
    return expected or edges, names, picks, sorted(set(picks) ^ set((expected or edges)[1:-1]))


def measure(src, edl=None, cuts=None, single=False, sound=False):
    file = Path(src).resolve(strict=True)
    if not file.is_file():
        raise ValueError("只接受本地文件")
    stream, frames = probe(file)
    fps = float(Fraction(stream["avg_frame_rate"]))
    times = np.array(
        [float(x.get("best_effort_timestamp_time", i / fps)) for i, x in enumerate(frames)]
    )
    keys = [i for i, x in enumerate(frames) if x["key_frame"]]
    stamps = times - times[0]
    native = np.array([stream["width"], stream["height"]])
    scaled = tuple(np.maximum(4, (np.round(native * 240 / native.max()) * 2).astype(int)).tolist())
    data = list(readvideo(file, scaled, stream.get("color_space")))
    if len(data) != len(times):
        raise ValueError("ffprobe 与 FFmpeg 帧数不同")

    def values(k):
        return np.array([a[k] for a in data])

    changes = values("delta")
    motion = values("step")
    ls = values("L")
    cs = values("C")
    top = values("topL")
    ed, labels, candidates, mismatch = choose(changes, edl, cuts, single)
    aa, peaks = audio(file, times[0]) if sound else (None, [])
    interior = np.ones(len(motion), bool)
    interior[ed[:-1]] = False
    shots = []
    for i, (s, e) in enumerate(zip(ed, ed[1:])):
        shift = motion[s + 1 : e]
        r = phase_test(shift, s + 1)
        onset = None
        if s > 0 and len(peaks):
            delta = peaks - stamps[s]
            onset = round(float(delta[np.argmin(abs(delta))]) * 1000, 2)
        shots.append(
            dict(
                id=i + 1,
                name=labels[i] if labels else "",
                start=s,
                end=e,
                length=e - s,
                in_time=rounded(stamps[s]),
                L=rounded(ls[s:e].mean()),
                C=rounded(cs[s:e].mean()),
                topL=rounded(top[s:e].mean()),
                delta=rounded(changes[s]),
                onset_ms=onset,
                **r,
            )
        )
    jumps = abs(ls[np.array(ed[1:-1], int)] - ls[np.array(ed[1:-1], int) - 1])
    t = stamps * fps
    dataquality = {
        "max_cfr_error_frames": rounded(np.max(abs(t - np.arange(len(t))))),
        "nonincreasing_time": (np.where(np.diff(t) <= 0)[0] + 1).tolist(),
        "same_picture_steps": np.where(interior & (changes < 0.001))[0].tolist(),
        "almost_black_or_white": [
            i for i, frame in enumerate(data) if max(frame["black"], frame["white"]) > 0.99
        ],
    }
    main = dict(
        file=file.name,
        stream=stream,
        fps=fps,
        frames=len(times),
        seconds=rounded(stamps[-1] + 1 / fps),
        keyframes=keys,
        measurement_size=scaled,
        actual_cut_candidates=candidates,
        disagree_frames=mismatch,
        quality=dataquality,
        mean_chroma=rounded(cs.mean()),
        mean_abs_cut_L=rounded(np.mean(jumps)) if jumps.size else None,
        movement=rounded(np.median(motion[interior])) if interior.any() else 0.0,
        audio=aa,
        shots=shots,
    )
    return main, data


def save(out, report, raw):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    for dest, rows in [("shots", report["shots"]), ("steps", raw)]:
        with (out / (dest + ".csv")).open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["index", *rows[0].keys()])
            for i, row in enumerate(rows):
                w.writerow([i, *[rounded(v) if type(v) is float else v for v in row.values()]])


def cli():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("movie", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--edl", type=Path)
    group.add_argument("--cuts", type=int)
    group.add_argument("--single", action="store_true")
    parser.add_argument("--sound", action="store_true")
    a = parser.parse_args()
    result, raw = measure(a.movie, a.edl, a.cuts, a.single, a.sound)
    save(a.out, result, raw)
    print(
        a.movie.name,
        result["frames"],
        "frames",
        result["fps"],
        "fps",
        len(result["shots"]),
        "segments",
    )
    print(
        "ΔL",
        result["mean_abs_cut_L"],
        "C*",
        result["mean_chroma"],
        "motion",
        result["movement"],
        "phase outliers",
        [s["id"] for s in result["shots"] if s["flag"]],
    )
    print("cuts to review", result["disagree_frames"], "audio", result["audio"])


if __name__ == "__main__":
    cli()
