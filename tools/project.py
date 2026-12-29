#!/usr/bin/env python3
"""Read, verify and reuse this project's public artifacts. No imports from the renderer."""

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, context):
    if not condition:
        raise ValueError(context)


def local(path):
    p = (ROOT / path).resolve()
    require(not Path(path).is_absolute() and p.is_relative_to(ROOT), f"Bad path: {path}")
    return p


def shot_number(value):
    match = re.fullmatch(r"[sS]?(\d{1,2})", value)
    if not match or not 1 <= int(match[1]) <= 36:
        raise argparse.ArgumentTypeError("Use a shot number from 1 to 36, e.g. S05")
    return int(match[1])


def get_shot(number, include_camera=False):
    """All original prompts, take decisions and adjoining shot names in a single response."""
    info = read("project.json")
    book = read(info["catalog"])
    shot = book["shots"][number - 1]
    nearby = book["shots"][max(0, number - 2) : number + 1]
    record = {
        "shot": shot,
        "view_url": f"{info['web']}#S{number:02}",
        "fps": book["fps"],
        "seconds": [round(shot[k] / book["fps"], 5) for k in ("start", "end")],
        "neighbors": [{"id": n["id"], "name": n["name"]} for n in nearby if n["id"] != number],
        "candidates": [book["takes"][c] for c in shot["options"]],
        "media_available": all(
            local(p).is_file()
            for p in [
                *(s["path"] for s in shot["sources"]),
                *(book["takes"][c]["path"] for c in shot["options"]),
            ]
        ),
    }
    if include_camera:
        record["camera"] = read(info["camera"])[number - 1]
    return record


def verify_shots(book, edit):
    cursor = 0
    expected = {k: [] for k in book["takes"]}
    for i, (shot, entry) in enumerate(zip(book["shots"], edit, strict=True), 1):
        code = shot.get("take")
        end = shot["end"]
        require(
            shot["id"] == entry["id"] == i
            and shot["start"] == entry["start"] == cursor < end == entry["end"],
            f"Gap, overlap or ID mismatch in S{i:02}",
        )
        require(
            entry["name"] == shot["name"] and shot["note"].strip(),
            f"Missing name or decision for S{i:02}",
        )
        require(
            entry.get("take") == code and len(entry["pin"]) == end - cursor,
            f"Invalid pin/take at S{i:02}",
        )
        require(all(o in expected for o in shot["options"]), f"Unknown option at S{i:02}")
        if code:
            frames = entry["frames"]
            take = book["takes"][code]
            require(
                code in shot["options"]
                and len(frames) == end - cursor
                and entry["model"] == take["model"],
                f"Take mismatch S{i:02}",
            )
            stride = frames[1] - frames[0]
            require(
                stride > 0
                and frames == list(range(frames[0], frames[-1] + 1, stride))
                and 0 <= frames[0] <= frames[-1] < take["frames"],
                f"Invalid source frames S{i:02}",
            )
            require("v2/" + entry["video"] == take["path"], f"Invalid take path S{i:02}")
            expected[code].append(
                dict(shot=i, first=frames[0], last=frames[-1], step=stride, count=len(frames))
            )
        cursor = end
    require(cursor == book["frames"], "Incorrect total duration")
    for k, uses in expected.items():
        require(uses == book["takes"][k]["used"], "Incorrect take usage " + k)
    return sum(bool(x) for x in expected.values())


def validate(full=False):
    info = read("project.json")
    book = read(info["catalog"])
    edit = read(info["camera"])
    boards = read(info["boards"])
    require(
        info["fps"] == book["fps"]
        and info["frames"] == book["frames"]
        and info["guide_y"] == book["guide"],
        "Project metadata does not match the cut",
    )
    require(len(edit) == info["shots"] and len(book["takes"]) == 11, "Missing shots or takes")
    used = verify_shots(book, edit)
    manifest = read(info["media_manifest"])

    def known(path):
        p = local(path)
        require(path in manifest or p.is_file(), "Missing source " + path)

    for key in ("main", "previous", "clean", "sheet"):
        known(book[key])
    for s in book["shots"]:
        for src in s["sources"]:
            known(src["path"])
    for group in boards:
        for item in group["items"]:
            known(item["file"])
    report = read(info["takes"])
    require(len(report) == len(book["takes"]), "Mismatched take report")
    cost = 0
    for key, t in book["takes"].items():
        req = read(f"v2/source/{key}.json")
        rec = read(f"v2/source/{key}.receipt.json")
        require(
            rec["take"] == key == t["code"] and rec["status"] == "succeeded",
            f"Wrong local receipt {key}",
        )
        require(
            t["sha256"] == rec["sha256"] == manifest[t["path"]]["sha256"], "Wrong digest " + key
        )
        require(
            req["prompt"] == t["prompt"]
            and req["params"] == t["params"]
            and req["images"] == [t["source"]],
            "Prompt mismatch " + key,
        )
        require(
            req["model"] == t["model"] == rec["model_id"]
            and t["points"] == rec["usage"]["points_consumed"],
            "Budget mismatch " + key,
        )
        require(
            any(
                all(t.get(field) == value for field, value in row.items())
                for row in report
                if row["code"] == key
            ),
            "Report mismatch " + key,
        )
        known(t["source"])
        cost += t["points"]
    with (ROOT / "v2/分镜表.csv").open(encoding="utf-8-sig", newline="") as handle:
        csv_shots = list(csv.DictReader(handle))
    for row, cut in zip(csv_shots, edit, strict=True):
        require(
            [int(row[k]) for k in ("镜号", "入点帧", "出点帧（不含）")]
            == [cut[k] for k in ("id", "start", "end")],
            "CSV frame mismatch",
        )
    for path, entry in manifest.items():
        f = local(path)
        if full:
            require(
                f.is_file(), f"Missing {path}. Extract weizhou-project.zip and run inside its root."
            )
            require(
                f.stat().st_size == entry["bytes"] and digest(f) == entry["sha256"],
                "Changed media " + path,
            )
    for p, expected in read("showcase/checksums.json").items():
        require(digest(local(p)) == expected, f"Proxy changed: {p}")
    return dict(
        ok=True,
        cut=info["cut"],
        shots=len(edit),
        frames=book["frames"],
        fps=book["fps"],
        takes=len(report),
        used=used,
        credits=cost,
        boards=len(boards),
        nodes=sum(len(b["items"]) for b in boards),
        full_media_checked=len(manifest) if full else 0,
    )


def init_project(target):
    """Start from neutral inputs. Copy neither the film nor any account material."""
    target = target.resolve()
    if target.exists():
        raise FileExistsError(f"Choose a new folder. Already exists: {target.name}")
    text = (ROOT / "workflow/开片单.md").read_text(encoding="utf-8")
    plan = json.loads(text.split("```json\n", 1)[1].split("\n```", 1)[0])
    target.mkdir(parents=True, exist_ok=False)
    (target / "media").mkdir()
    (target / "workflow").mkdir()
    for path in (ROOT / "workflow").iterdir():
        if path.is_file() and path.suffix in {".py", ".md", ".txt", ".html"}:
            shutil.copyfile(path, target / "workflow" / path.name)
    shutil.copyfile(ROOT / "LICENSE", target / "LICENSE")
    (target / "plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (target / "README.md").write_text(
        "# 新片\n\n填写[开片单](workflow/开片单.md)，把自己的素材放进 media，按需修改 plan.json。\n\n"
        "从本目录运行 `python3 workflow/rough_cut.py plan.json out/01`，再打开 `out/01/看片.html`。"
        "再次试剪要换新输出目录。\n\n[工具说明](workflow/README.md) · [工作流来源](https://github.com/odinzx/weizhou-island)。"
        "随附 MIT 许可适用于原工具，新增素材权利由你管理。\n",
        encoding="utf-8",
    )
    return {
        "created": target.name,
        "brief": "workflow/开片单.md",
        "plan": "plan.json",
        "media": "media/",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("overview")
    shot = sub.add_parser("shot")
    shot.add_argument("id", type=shot_number)
    shot.add_argument("--camera", action="store_true")
    query = sub.add_parser("search")
    query.add_argument("text")
    verify = sub.add_parser("verify")
    verify.add_argument("--media", action="store_true")
    init = sub.add_parser("init")
    init.add_argument("directory", type=Path)
    args = p.parse_args()
    if args.command == "overview":
        result = read("project.json")
    elif args.command == "verify":
        result = validate(args.media)
    elif args.command == "shot":
        result = get_shot(args.id, args.camera)
    elif args.command == "search":
        book = read(read("project.json")["catalog"])
        result = [
            {k: s[k] for k in ("id", "name", "start", "end", "method", "take")}
            for s in book["shots"]
            if args.text.casefold()
            in json.dumps(
                [s, *[book["takes"][key] for key in s["options"]]], ensure_ascii=False
            ).casefold()
        ]
    else:
        result = init_project(args.directory)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, IndexError) as e:
        sys.exit(f"Project error: {e}")
