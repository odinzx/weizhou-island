#!/bin/zsh
# Offline V2 export. No accounts, network requests or paid tasks.
set -euo pipefail
cd "${0:A:h}"
export PYTHONDONTWRITEBYTECODE=1
pyrun="${PYTHON:-../.venv/bin/python}"
if [[ ! -x "$pyrun" ]]; then pyrun=python3; fi
dest="${OUTPUT:-../交付/V2}"
studio="${STUDIO:-../制作资产/剪辑母版}"
build=../.work/v2
mode=${1:-both}
case "$mode" in both|main|clean|studio) ;; *) echo "usage: ./v2/render.sh [both|main|clean|studio]" >&2; exit 2;; esac
mkdir -p "$build" "$dest"
if [[ "$mode" == studio ]];then mkdir -p "$studio";fi
"$pyrun" src/sequence.py
"$pyrun" src/mix.py
swiftc -O src/main.swift src/Stage.swift -o "$build/projector"
keys=$("$pyrun" -c "import json;print(','.join('%.7f'%(s['start']/24)for s in json.load(open('edit.json'))))")
raw=(-f rawvideo -pixel_format rgba64le -video_size 3840x2160 -framerate 24 -i -)
tag=(-color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -video_track_timescale 24000)
filter='scale=1920:1080:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=limited'
function validate_timing(){
  test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$1")" = 576
}
function weizhou_export(){
    local label="$1" out="$dest/.$1-$$.mp4" master="$studio/.$1-$$.mov"
    shift
    local -a masterargs
    masterargs=()
    if [[ "$mode" == studio ]];then
        masterargs=(-map 0:v:0 -map 1:a:0 -map_metadata -1 -vf "$filter,format=yuv422p10le" "${tag[@]}"
            -c:v prores_ks -threads:v 7 -profile:v 3 -vendor apl0 -c:a pcm_s24le -ar 48000 -movflags +write_colr
            -metadata "title=$label" "$master")
    fi
    echo "Export | $label"
    "$build/projector" movie 3840 0 576 --deep "$@" |
    ffmpeg -nostdin -hide_banner -loglevel error -y "${raw[@]}" -i sound/mix.wav \
        -map 0:v:0 -map 1:a:0 -map_metadata -1 -vf "$filter,format=yuv420p" "${tag[@]}" \
        -c:v libx264 -x264-params 'colorprim=bt709:transfer=bt709:colormatrix=bt709' -threads:v 9 -crf 14 -preset slow -profile:v high -level:v 4.1 -refs 4 \
        -g 96 -keyint_min 1 -sc_threshold 0 -force_key_frames "$keys" -forced-idr 1 \
        -maxrate 43M -bufsize 50M -tag:v avc1 -c:a aac -ar 48000 -b:a 288k -ac 2 -movflags +write_colr+faststart \
        -metadata title="$label" -metadata comment="火山留下一湾海 · AI 创作影像和原创声音 · Weizhou Island · V2" "$out" "${masterargs[@]}"
    validate_timing "$out"
    mv -f "$out" "$dest/$label.mp4"
    if [[ "$mode" == studio ]];then
        validate_timing "$master"
        mv -f "$master" "$studio/$label.mov"
    fi
}
function weizhou_overlay(){
    local out="$studio/.text-$$.mov"
    echo 'Export | 独立透明字幕'
    "$build/projector" movie 3840 0 576 --deep --overlay |
    ffmpeg -nostdin -hide_banner -loglevel error -y "${raw[@]}" -map 0:v:0 -map_metadata -1 -an \
      -vf "$filter,format=yuva444p10le" "${tag[@]}" -c:v prores_ks -profile:v 4 -vendor apl0 -threads:v 9 -alpha_bits 16 -movflags +write_colr "$out"
    validate_timing "$out"
    mv -f "$out" "$studio/弧线字幕.mov"
}
if [[ "$mode" != clean ]];then weizhou_export 涠洲岛;fi
if [[ "$mode" != main ]];then weizhou_export 涠洲岛-无字版 --clean;fi
if [[ "$mode" != clean ]];then "$pyrun" src/look.py "$dest";fi
if [[ "$mode" == studio ]];then
    weizhou_overlay
    for f in score ambience sync mix;do cp "sound/$f.wav" "$studio/$f.wav";done
    "$pyrun" src/timeline.py "$studio"
fi
