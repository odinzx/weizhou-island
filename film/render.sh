#!/bin/zsh
# macOS + Metal, Swift, Python 3.12 and FFmpeg with libx264. All inputs live in film.
set -euo pipefail
cd "${0:A:h}"
PY="${PYTHON:-../.venv/bin/python}"
if [[ ! -x "$PY" ]];then PY=python3;fi
dest="${OUTPUT:-../交付}"
mkdir -p "$dest" ../.work
track=${1:-both}
if [[ "$track" != clean && "$track" != main && "$track" != both ]];then
  echo "usage: ./film/render.sh [main|clean|both]" >&2; exit 2
fi
"$PY" src/sequence.py
"$PY" src/mix.py
swiftc -O src/main.swift src/Stage.swift -o ../.work/projector
# Two samples on each axis for the spray, type, flapping wings and fine graticule.
inw=3840
inh=$((inw*9/16))
keys=$("$PY" -c "import json;print(','.join('%.7f'%(s['start']/24)for s in json.load(open('edit.json'))))")
function export_weizhou_movie(){
  local name="$1"
  shift
  echo "⤷ $name.mp4"
  local out="$dest/.$name-$$.mp4"
  ../.work/projector movie "$inw" 0 576 "$@" |
  ffmpeg -nostdin -hide_banner -loglevel error -y \
    -f rawvideo -pixel_format bgra -video_size "${inw}x${inh}" -framerate 24 -i - -i sound/mix.wav \
    -map 0:v:0 -map 1:a:0 -map_metadata -1 \
    -vf 'scale=1920:1080:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=limited' \
    -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv \
    -c:v libx264 -x264-params 'colorprim=bt709:transfer=bt709:colormatrix=bt709' -threads:v 10 -crf 14.5 -preset slow -profile:v high -level:v 4.1 -refs 4 \
    -g 96 -keyint_min 1 -sc_threshold 0 -force_key_frames "$keys" -forced-idr 1 \
    -maxrate 40M -bufsize 48M -tag:v avc1 -video_track_timescale 24000 \
    -c:a aac -ar 48000 -b:a 256k -ac 2 -movflags +write_colr+faststart \
    -metadata title="$name" -metadata comment="火山留下一湾海 · AI 创作影像与原创声音 · Weizhou Island" \
    "$out"
  test "$(ffprobe -v error -select_streams v -show_entries stream=nb_frames -of csv=p=0 "$out")" = 576
  mv -f "$out" "$dest/$name.mp4"
}
if [[ "$track" != clean ]];then export_weizhou_movie 涠洲岛;fi
if [[ "$track" != main ]];then export_weizhou_movie 涠洲岛-无字版 --clean;fi
if [[ "$track" != clean ]];then "$PY" src/look.py "$dest";fi
