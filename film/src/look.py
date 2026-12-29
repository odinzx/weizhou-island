"""Build the cover and a 6 by 6 contact print from a real MP4 readback."""

import json
import subprocess as sp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT.parent / "交付"
edit = json.loads((ROOT / "edit.json").read_text())
movie = out / "涠洲岛.mp4"
# Select decisive poses from the cut. Frame numbers are zero-based.
picks = {
    1: 16,
    2: 62,
    3: 80,
    4: 108,
    5: 134,
    6: 151,
    10: 193,
    12: 221,
    14: 250,
    17: 292,
    20: 318,
    26: 401,
    35: 470,
    36: 512,
}
centers = [picks.get(x["id"], (x["start"] + x["end"]) // 2) for x in edit]
for f, x in zip(centers, edit):
    assert x["start"] <= f < x["end"]


def render(frames, filters, name):
    sel = "+".join("eq(n\\,%d)" % k for k in frames)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-i",
        str(movie),
        "-vf",
        "select=" + sel + "," + filters,
        "-fps_mode",
        "passthrough",
        "-frames:v",
        "1",
        "-q:v",
        "1",
        "-update",
        "1",
        str(out / name),
    ]
    sp.run(cmd, check=True)


# Force the JPEG colour conversion from the tagged video space to the normal
# full range JPEG matrix. Do not rely on the decoder's fallback for untagged JPEGs.
render(
    centers,
    "scale=480:270:flags=lanczos+accurate_rnd:in_color_matrix=bt709:out_color_matrix=bt601:out_range=full,format=yuvj444p,tile=6x6:padding=4:margin=0:color=0x141414",
    "涠洲岛-36镜.jpg",
)
render(
    [512],
    "scale=1920:1080:flags=lanczos+accurate_rnd:in_color_matrix=bt709:out_color_matrix=bt601:out_range=full,format=yuvj444p",
    "涠洲岛-封面.jpg",
)
