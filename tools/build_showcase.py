"""Build a no-network, local 36-shot viewer from the V2 catalog and the two proxies."""

import argparse
import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def script_json(value):
    return (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )


def compile_page(standalone=False):
    data = json.loads((ROOT / "v2/镜头档案.json").read_text(encoding="utf-8"))
    data.update(
        main="showcase/film.mp4",
        sheet="showcase/shots.jpg",
        version="V2 · 720p",
        preview=True,
        project="https://github.com/odinzx/weizhou-island",
    )
    for key in ("previous", "clean"):
        data.pop(key, None)
    for t in data["takes"].values():
        t.pop("path", None)
    for s in data["shots"]:
        for src in s["sources"]:
            path = src["path"]
            src["label"] = path
            # Keep this proxy identical even when full-resolution inputs are available.
            if standalone or Path(path).suffix not in {".py", ".metal", ".swift"}:
                del src["path"]
    embed = ""
    if standalone:
        for key, label in (("main", "Film"), ("sheet", "Sheet")):
            b64 = base64.b64encode((ROOT / data.pop(key)).read_bytes()).decode("ascii")
            embed += (
                f'<script id="embedded{label}" type="application/octet-stream">{b64}</script>\n'
            )
    template = (ROOT / "workflow/room.html").read_text(encoding="utf-8")
    return template.replace(
        '<script type="application/json" id="data">',
        embed + '<script type="application/json" id="data">',
    ).replace("__DATA__", script_json(data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--standalone", type=Path, help="Write a self-contained HTML file to this new path."
    )
    args = parser.parse_args()
    if args.standalone:
        with args.standalone.open("x", encoding="utf-8") as fp:
            fp.write(compile_page(True))
    else:
        (ROOT / "index.html").write_text(compile_page(), encoding="utf-8")
