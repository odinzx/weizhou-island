"""Compile a single local HTML review page. No server, tracking or remote data."""

import argparse
import json
import os
import subprocess as sp
from fractions import Fraction
from pathlib import Path
from urllib.parse import quote, urlparse


def video_data(path):
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,nb_frames,avg_frame_rate,duration",
        "-of",
        "json",
        str(path),
    ]
    v = json.loads(sp.check_output(cmd))["streams"][0]
    rate = float(Fraction(v["avg_frame_rate"]))
    count = int(v.get("nb_frames") or round(float(v["duration"]) * rate))
    return rate, count, [v["width"], v["height"]]


def manifest(video, edl):
    rate, count, aspect = video_data(video)
    shots = (
        json.loads(Path(edl).read_text(encoding="utf-8-sig"))
        if edl
        else [{"start": 0, "end": count}]
    )
    if isinstance(shots, dict):
        shots = shots.get("shots", shots.get("cuts"))
    if not shots:
        raise ValueError("No shots in edit list")
    if isinstance(shots[0], int):
        bounds = shots if shots[-1] == count else [*shots, count]
        shots = [dict(start=a, end=b) for a, b in zip(bounds, bounds[1:])]
    else:
        shots = [
            {k: s[k] for k in ("name", "start", "end", "note", "method") if k in s} for s in shots
        ]
        for i, s in enumerate(shots):
            s.setdefault("end", shots[i + 1]["start"] if i + 1 < len(shots) else count)
    return dict(
        title=video.stem,
        id=video.stem + "-" + str(count),
        version="当前",
        fps=rate,
        frames=count,
        main=str(video),
        aspect=aspect,
        shots=shots,
    )


def build(data, out, root):
    out = out.resolve()
    root = root.resolve()

    def url(name):
        p = (root / name).resolve(strict=True)
        if not p.is_file() or not p.is_relative_to(root):
            raise ValueError(f"Only project files are allowed: {name}")
        return quote(os.path.relpath(p, out.parent), safe="/-_.")

    data.setdefault("takes", {})
    data.setdefault("version", "当前")
    data.setdefault("id", data["title"])
    data.setdefault("aspect", [16, 9])
    if data.get("project") and urlparse(data["project"]).scheme != "https":
        raise ValueError("Project link must use HTTPS")
    for key in ["main", "clean", "previous", "sheet"]:
        if data.get(key):
            data[key] = url(data[key])
    if "sheet" in data:
        nx, ny, w, h, g = data["grid"]
        if nx * ny < len(data["shots"]) or min(nx, ny, w, h) < 1 or g < 0:
            raise ValueError("Wrong sheet geometry")
    if data["fps"] <= 0 or not data["frames"]:
        raise ValueError("Use a positive FPS and frame count")
    pos = 0
    for i, s in enumerate(data["shots"], 1):
        s.setdefault("id", i)
        s.setdefault("name", f"第 {i} 镜")
        if s["id"] != i or s["start"] != pos or s["end"] <= pos:
            raise ValueError(f"Check cut {i}")
        pos = s["end"]
        if data.get("previous") and not s.get("previous"):
            s["previous"] = [s["start"], s["end"]]
        if s.get("take") and "options" not in s:
            s["options"] = [s["take"]]
        for t in s.get("options", []):
            if t not in data["takes"]:
                raise ValueError(f"Unknown take {t}")
        for src in s.get("sources", []):
            src["label"] = Path(src["path"]).name
            src["path"] = url(src["path"])
    for t in data["takes"].values():
        t["path"] = url(t["path"])
    if pos != data["frames"]:
        raise ValueError("Last cut does not match video length")
    body = Path(__file__).with_name("room.html").read_text()
    js = (
        json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body.replace("__DATA__", js))
    print(out.name, len(data["shots"]), "shots", len(data["takes"]), "takes")


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="生成本地审片页。输入可用镜头档案 JSON 或一支恒定帧率影片。"
    )
    p.add_argument("source", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--root", type=Path, default=Path.cwd(), help="档案中所有素材路径的基准目录")
    p.add_argument("--edl", type=Path, help="输入影片时传入剪辑表 JSON，起点包含、终点不含")
    args = p.parse_args()
    data = (
        json.loads(args.source.read_text())
        if args.source.suffix.lower() == ".json"
        else manifest(args.source.resolve(), args.edl)
    )
    build(data, args.out, args.root)
