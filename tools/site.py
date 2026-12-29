"""Build the self-contained Pages directory. Copy only catalog fields used by the viewer."""

import argparse
import json
import shutil
from pathlib import Path

from project import ROOT, digest, read, require, validate


def build(dest, master):
    validate()
    if master:
        require(
            digest(master) == read("v2/report/readback.json")["film"]["sha256"],
            "Expected the published V2 sound film. Omit --master for a 720p-only build.",
        )
    dest.mkdir(exist_ok=False, parents=True)
    for name in (
        "index.html",
        "mark.svg",
        "touch-icon.png",
        "studio.svg",
        "studio-small.svg",
        "screen.css",
        "screen.js",
        "thumbs.jpg",
    ):
        shutil.copyfile(ROOT / "site" / name, dest / name)
    for name in ("film.mp4", "cover.jpg", "shots.jpg", "share.jpg"):
        shutil.copyfile(ROOT / "showcase" / name, dest / name)
    for name in ("LICENSE", "MEDIA.md"):
        shutil.copyfile(ROOT / name, dest / name)
    if master:
        shutil.copyfile(master, dest / "film-1080.mp4")
    data = read("v2/镜头档案.json")
    fields = ("id", "name", "start", "end", "method", "note", "options", "sources")
    shots = [{key: s[key] for key in fields} for s in data["shots"]]
    keys = ("name", "params", "points", "used", "prompt")
    takes = {k: {key: t[key] for key in keys} for k, t in data["takes"].items()}
    body = json.dumps(
        {
            "fps": data["fps"],
            "frames": data["frames"],
            "shots": shots,
            "takes": takes,
            "master": bool(master),
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    (dest / "shots.js").write_text("window.filmData=" + body + ";\n", encoding="utf-8")
    (dest / ".nojekyll").touch()
    print(dest.name, len(shots), "shots,", len(takes), "takes, 1080p:", bool(master))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--master", type=Path)
    args = parser.parse_args()
    build(args.dest, args.master)
