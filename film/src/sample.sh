#!/bin/zsh
set -euo pipefail
cd "${0:A:h:h}"
mkdir -p ../.work/view
ex=()
if [[ -n "${CLEAN:-}" ]];then ex+=(--clean);fi
width=${WIDTH:-960}
height=$((width*9/16))
../.work/projector frames "$width" "$@" $ex | ffmpeg -nostdin -v error -y -f rawvideo -pix_fmt bgra -s ${width}x${height} -r 24 -i - -q:v 1 -start_number 1 ../.work/view/shot-%03d.jpg
