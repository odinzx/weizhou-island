"""Restore all 53 board nodes from the public, local snapshot. No network access."""

import argparse
import shutil
import tempfile
from pathlib import Path

from project import local, read, require, validate


def restore(dest):
    dest = dest.resolve()
    if dest.exists():
        raise FileExistsError("Choose a new output directory")
    validate(True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / "boards"
        count = 0
        for group in read("docs/boards/index.json"):
            name = group["name"]
            require(name == Path(name).name and name not in (".", ".."), "Invalid board name")
            sub = folder / name
            sub.mkdir(parents=True)
            for item in group["items"]:
                filename = item["name"]
                require(
                    filename == Path(filename).name and filename not in (".", ".."),
                    "Invalid filename",
                )
                path = sub / filename
                require(not path.exists(), "Duplicate node")
                shutil.copyfile(local(item["file"]), path)
                count += 1
        require(not dest.exists(), "Output directory already exists")
        folder.rename(dest)
    print(count, "nodes restored")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    try:
        restore(args.dest)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
