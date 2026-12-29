#!/usr/bin/env python3
"""Make a local hard-cut animatic from frame decisions, optional score and notes.
Only FFmpeg decodes and encodes media. No generator, account or network required.
"""

import argparse
import json
import math
import subprocess as sp
import sys
import tempfile
from pathlib import Path

from build_room import build, video_data

FF = ["ffmpeg", "-v", "error", "-nostdin", "-xerror"]


def run(cmd):
    sp.run(FF + cmd, check=True)


def local(root, name):
    p = (root / name).resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError("Media must be in the project")
    return p


def integer(n, minimum=0):
    if type(n) is not int or n < minimum:
        raise ValueError(f"Expected integer >= {minimum}, received {n}")
    return n


def read_plan(path, root):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    fps = integer(data["fps"], 1)
    w, h = [integer(a, 16) for a in data.get("size", [1280, 720])]
    if w % 2 or h % 2:
        raise ValueError("Width and height must be even")
    if not data.get("shots"):
        raise ValueError("Include at least one shot")
    rows = []
    start = 0
    for i, item in enumerate(data["shots"], 1):
        n = integer(item["length"], 1)
        first = integer(item.get("first", 0))
        step = integer(item.get("step", 1), 1)
        file = local(root, item["file"])
        still = file.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
        focus = item.get("crop", [0.5, 0.5])
        if len(focus) != 2 or not all(0 <= x <= 1 for x in focus):
            raise ValueError("Crop offsets must be fractions")
        if still:
            if first or step != 1:
                raise ValueError("Do not set frame selection on a still image")
            mode = "静帧"
        else:
            rate, total, _ = video_data(file)
            if first + (n - 1) * step >= total:
                raise ValueError(f"{file.name} too short for shot {i}")
            mode = f"原帧 {first}–{first + (n - 1) * step}  ·  步长 {step}"
            if abs(rate - fps) > 0.001:
                print(
                    "注意",
                    file.name,
                    "由原",
                    round(rate, 3),
                    "fps 逐帧放到",
                    fps,
                    "fps，动作速度将变化。",
                )
        rows.append(
            dict(
                id=i,
                name=item.get("name") or file.stem,
                path=str(file.relative_to(root)),
                first=first,
                length=n,
                step=step,
                crop=focus,
                still=still,
                start=start,
                end=start + n,
                method=mode,
                note=item.get("note", ""),
                sources=[dict(path=str(file.relative_to(root)), text=item.get("prompt", ""))],
            )
        )
        start += n
    return data, rows, fps, w, h, start


def decode(root, row, wh, output):
    w, h = wh
    a, b = row["crop"]
    f = row["first"]
    n = row["length"]
    step = row["step"]
    inp = local(root, row["path"])
    filters = []
    if row["still"]:
        filters = ["trim=end_frame=1"]
    else:
        filters = [f"trim=start_frame={f}:end_frame={f + (n - 1) * step + 1}"]
        if step > 1:
            filters.append(f"select=not(mod(n\\,{step}))")
    filters.extend(
        [
            f"scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2:flags=lanczos:out_color_matrix=bt709:out_range=tv",
            f"crop={w}:{h}:(in_w-out_w)*{float(a)}:(in_h-out_h)*{float(b)}",
            "setsar=1",
            "format=yuv420p",
        ]
    )
    if row["still"] and n > 1:
        filters.append(f"loop=loop={n - 1}:size=1:start=0")
    cmd = FF + [
        "-threads",
        "3",
        "-protocol_whitelist",
        "file,pipe",
        "-i",
        str(inp),
        "-map",
        "0:v:0",
        "-an",
        "-sn",
        "-vf",
        ",".join(filters),
        "-fps_mode",
        "passthrough",
        "-frames:v",
        str(n),
        "-f",
        "rawvideo",
        "-",
    ]
    received = 0
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        while buf := proc.stdout.read(1024 * 1024):
            received += len(buf)
            output.write(buf)
        if proc.wait() or received != w * h * 3 // 2 * n:
            raise ValueError("Truncated shot " + str(row["id"]))


def assemble(path, out, root):
    root = root.resolve(strict=True)
    out = out.resolve()
    if not out.is_relative_to(root) or out.exists():
        raise ValueError("Choose a new output folder inside the project")
    meta, rows, fps, w, h, total = read_plan(path, root)
    aud = local(root, meta["audio"]) if meta.get("audio") else None
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".edit-") as d:
        tmp = Path(d)
        movie = tmp / "cut.mp4"
        cmd = FF + [
            "-f",
            "rawvideo",
            "-pix_fmt",
            "yuv420p",
            "-s:v",
            f"{w}x{h}",
            "-framerate",
            str(fps),
            "-i",
            "pipe:0",
        ]
        if aud:
            cmd += [
                "-protocol_whitelist",
                "file,pipe",
                "-i",
                str(aud),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-af",
                "aresample=48000,apad,atrim=end_sample="
                + str(round(total / fps * 48000))
                + ",asetpts=N/SR/TB",
                "-c:a",
                "aac",
                "-b:a",
                "224k",
                "-ac",
                "2",
                "-ar",
                "48000",
            ]
        else:
            cmd += ["-an"]
        keys = ",".join(f"{s['start'] / fps:.8f}" for s in rows)
        cmd += [
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-sc_threshold",
            "0",
            "-force_key_frames",
            keys,
            "-movflags",
            "+faststart",
            "-map_metadata",
            "-1",
            str(movie),
        ]
        output = sp.Popen(cmd, stdin=sp.PIPE)
        try:
            with output.stdin as stream:
                for row in rows:
                    decode(root, row, (w, h), stream)
            if output.wait() != 0:
                raise ValueError("FFmpeg encoder failed")
        finally:
            if output.poll() is None:
                output.terminate()
                output.wait()
        rate, count, aspect = video_data(movie)
        if (rate, count, aspect) != (fps, total, [w, h]):
            raise ValueError("Unexpected output timing")
        nx = math.ceil(math.sqrt(len(rows)))
        ny = math.ceil(len(rows) / nx)
        thumbw = 360 if w >= h else 216
        thumbh = 2 * round(thumbw * h / w / 2)
        sel = "+".join("eq(n\\,%d)" % ((s["start"] + s["end"] - 1) // 2) for s in rows)
        filters = f"select={sel},scale={thumbw}:{thumbh}:in_color_matrix=bt709:out_color_matrix=bt601:out_range=full,format=yuvj444p,tile={nx}x{ny}:padding=4:color=0x101618"
        run(
            [
                "-i",
                str(movie),
                "-an",
                "-vf",
                filters,
                "-q:v",
                "2",
                "-frames:v",
                "1",
                "-update",
                "1",
                str(tmp / "sheet.jpg"),
            ]
        )

        def save(p, x):
            p.write_text(json.dumps(x, ensure_ascii=False, indent=2) + "\n")

        save(tmp / "edit.json", rows)
        prefix = out.relative_to(root)
        book = dict(
            title=meta.get("title", path.stem),
            subtitle=meta.get("subtitle", ""),
            id=str(prefix),
            main=str(prefix / "cut.mp4"),
            sheet=str(prefix / "sheet.jpg"),
            grid=[nx, ny, thumbw, thumbh, 4],
            fps=fps,
            frames=count,
            aspect=aspect,
            version=meta.get("version", "试剪"),
            shots=rows,
        )
        if meta.get("guide") is not None:
            book["guide"] = meta["guide"]
        save(tmp / "index.json", book)
        # Move only a fully encoded preview. A failed shot never overwrites a previous cut.
        if out.exists():
            raise FileExistsError(out)
        tmp.rename(out)
    build(book, out / "看片.html", root)
    print(
        out.name,
        len(rows),
        "镜",
        count,
        "帧",
        f"{total / fps:.3f} s",
        f"{w} × {h}",
        "独立声音" if aud else "无声",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--root", type=Path, default=Path.cwd(), help="所有素材路径的基准目录")
    a = p.parse_args()
    try:
        assemble(a.plan, a.out, a.root)
    except (OSError, ValueError, KeyError, sp.SubprocessError) as e:
        sys.exit("粗剪未完成。" + str(e))
