#!/bin/zsh
set -euo pipefail
cd "${0:A:h:h}"
batch=${1:-test}
mkdir -p ../.work
for style in norm guide;do
  opts=()
  if [[ $style = guide ]];then opts=(--clean --guide);fi
  ../.work/projector sheet 960 $opts | ffmpeg -nostdin -v error -y -f rawvideo -pix_fmt bgra -s 960x540 -r 24 -i - -vf 'scale=400:225:flags=lanczos,tile=6x6:padding=3:color=0x131414' -q:v 1 -frames:v 1 "../.work/$batch-$style.jpg"
done
