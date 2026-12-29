"""Run once per source take. Examine 4-cycle cadence and retain evidence locally."""

import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root.parent / "workflow"))
from inspect_film import measure  # noqa: E402 - local workflow path set above


def run(f):
    key = f.parent.name
    record = json.loads((root / "source" / (key + ".receipt.json")).read_text())
    prompt = json.loads((root / "source" / (key + ".json")).read_text())
    assert record["model_id"] == prompt["model"] and record["status"] == "succeeded"
    r, d = measure(f, single=True)
    sel = r["shots"][0]
    return dict(
        code=key,
        src=str(f.relative_to(root)),
        sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
        model=prompt["model"],
        points=record["usage"]["points_consumed"],
        fps=r["fps"],
        frames=r["frames"],
        width=r["stream"]["width"],
        height=r["stream"]["height"],
        quality=r["quality"],
        motion=sel["p50"],
        phase4=sel["phase4"],
        flag=sel["flag"],
    )


def main():
    with ThreadPoolExecutor(max_workers=2) as tp:
        rows = list(tp.map(run, sorted(root.glob("media/*/*.mp4"))))
    print("takes", len(rows), "points", sum(r["points"] for r in rows))
    for r in rows:
        print(r["code"], r["motion"], r["phase4"], r["flag"], r["quality"]["same_picture_steps"])
    (root / "report/takes.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
