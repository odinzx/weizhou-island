#!/bin/zsh
set -euo pipefail
cd "${0:A:h}"
export PYTHONDONTWRITEBYTECODE=1
pyrun="${PYTHON:-../.venv/bin/python}"
if [[ ! -x "$pyrun" ]]; then pyrun=python3; fi
dest="${OUTPUT:-../交付/V2}"
studio="${STUDIO:-../制作资产/剪辑母版}"
build=../.work/v2
mkdir -p "$build" report
"$pyrun" src/check.py "$dest"
"$pyrun" src/track.py "$dest"
"$pyrun" ../workflow/inspect_film.py "$dest/涠洲岛.mp4" --edl edit.json --sound --out report/print
swiftc -O -parse-as-library ../film/src/playback.swift -o "$build/readback"
"$build/readback" "$dest/涠洲岛.mp4" "$dest/涠洲岛-无字版.mp4" | tee report/apple-decode.txt
swiftc -O ../film/src/realtime.swift -o "$build/watch"
"$build/watch" "$dest/涠洲岛.mp4" | tee report/apple-play.txt
if [[ "${1:-}" == studio ]];then
    "$pyrun" src/check_master.py "$studio"
fi
