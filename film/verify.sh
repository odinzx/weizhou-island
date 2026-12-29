#!/bin/zsh
# Decode both pictures twice, through FFmpeg and the Apple media stack.
set -euo pipefail
cd "${0:A:h}"
PY="${PYTHON:-../.venv/bin/python}"
if [[ ! -x "$PY" ]];then PY=python3;fi
mkdir -p checks ../.work
"$PY" src/check.py
swiftc -target "$(uname -m)-apple-macos15.0" -parse-as-library -O src/playback.swift -o ../.work/readback
../.work/readback ../交付/涠洲岛.mp4 ../交付/涠洲岛-无字版.mp4 | tee checks/Apple.txt
cd ../交付
shasum -a 256 涠洲岛.mp4 涠洲岛-无字版.mp4 涠洲岛-封面.jpg 涠洲岛-36镜.jpg >../film/checks/SHA256SUMS
shasum -a 256 -c ../film/checks/SHA256SUMS
