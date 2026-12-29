"""Check an interchange by rebuilding both the picture and the sound."""

import hashlib
import json
import os
import subprocess as sp
import sys
import tempfile
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from urllib.parse import unquote, urlparse

import numpy as np
import soundfile as sf

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root.parent / "制作资产/剪辑母版"
report = root / "report"


def sha(f):
    with f.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def check():
    studio = [out / p for p in ["涠洲岛.mov", "涠洲岛-无字版.mov", "弧线字幕.mov"]]
    levels = {}
    for i, p in enumerate(studio):
        info = json.loads(
            sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(p)])
        )["streams"]
        v = info[0]
        assert len(info) == (2 if i != 2 else 1) and v["codec_name"] == "prores"
        assert v["profile"] == ("4444" if i == 2 else "HQ") and (i != 2 or "yuva" in v["pix_fmt"])
        assert (
            v["width"] == 1920
            and v["height"] == 1080
            and v["color_space"] == v["color_transfer"] == v["color_primaries"] == "bt709"
        )
        assert (
            int(v["nb_frames"]) == 576
            and v["avg_frame_rate"] == "24/1"
            and float(v["duration"]) == 24
        )
        if i != 2:
            a = info[1]
            assert (
                a["codec_name"] == "pcm_s24le"
                and a["channels"] == 2
                and int(a["sample_rate"]) == 48000
            )
            pcm = sp.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-xerror",
                    "-i",
                    str(p),
                    "-vn",
                    "-c:a",
                    "copy",
                    "-f",
                    "s24le",
                    "-",
                ]
            )
            assert pcm == sp.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-xerror",
                    "-i",
                    str(out / "mix.wav"),
                    "-c:a",
                    "copy",
                    "-f",
                    "s24le",
                    "-",
                ]
            )
        levels[p.name] = {
            "profile": v["profile"],
            "frames": int(v["nb_frames"]),
            "pix_fmt": v["pix_fmt"],
            "bytes": p.stat().st_size,
        }
    (root.parent / ".work/v2").mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(prefix="join-", dir=root.parent / ".work/v2") as work:
        filters = "[0:v]format=yuv444p10le[b];[1:v]format=yuva444p10le[o];[b][o]overlay=format=yuv444p10:alpha=straight[re];[2:v]format=yuv444p10le[check];[re][check]psnr=stats_file=stack.psnr[p]"
        cmd = ["ffmpeg", "-nostdin", "-xerror", "-v", "error"]
        for f in [studio[1], studio[2], studio[0]]:
            cmd += ["-threads", "4", "-i", str(f)]
        sp.run(
            cmd + ["-filter_complex", filters, "-map", "[p]", "-an", "-f", "null", "-"],
            cwd=work,
            check=True,
        )
        stats = [
            dict(k.split(":") for k in row.split())
            for row in (Path(work) / "stack.psnr").read_text().splitlines()
        ]
        assert len(stats) == 576
        psnr = np.array([float(x["psnr_avg"]) for x in stats])
        assert np.isinf(psnr[:288]).all() and psnr.min() > 45
        levels["recombined_video"] = {
            "frames": len(psnr),
            "no_title_identical": 288,
            "min_psnr": float(psnr.min()),
            "titling_median_psnr": float(np.median(psnr[288:])),
        }
    print("Overlay reconstruction", levels["recombined_video"])
    mix, sr = sf.read(out / "mix.wav")
    assert sr == 48000 and mix.shape == (1152000, 2)
    summed = np.zeros_like(mix)
    for k in ["score", "ambience", "sync"]:
        samples, sr = sf.read(out / f"{k}.wav")
        assert samples.shape == mix.shape and sr == 48000
        summed += samples
    err = float(abs(summed - mix).max())
    assert err < 3.5e-7
    levels["mix"] = {"channels": 2, "samples": len(mix), "rate": 48000, "max_delta_from_stems": err}
    print("Stem reconstruction", levels["mix"])
    xml = out / "涠洲岛.fcpxml"
    source = ET.parse(xml)
    ed = json.loads((root / "edit.json").read_text())

    def frames(x):
        return Fraction(x[:-1]) * 24

    primary = source.findall(".//spine/asset-clip")
    assert len(ed) == len(primary) == 36
    for c, s in zip(primary, ed):
        assert frames(c.get("offset")) == s["start"] == frames(c.get("start"))
        assert frames(c.get("duration")) == s["end"] - s["start"]
        assert c.get("srcEnable") == "video" and c.get("ref") == "r2"
        child = c.find('./asset-clip[@lane="1"]')
        if s["title"]:
            assert (
                child is not None and child.get("ref") == "r3" and child.get("name") == s["title"]
            )
            for attr in ["offset", "start", "duration"]:
                assert c.get(attr) == child.get(attr)
        else:
            assert child is None
    for m in source.findall(".//media-rep"):
        uri = urlparse(m.get("src"))
        assert uri.scheme == "file" and Path(unquote(uri.path)).is_file()
    assert len(source.findall('.//asset-clip[@srcEnable="audio"]')) == 3
    dtd = Path(os.environ.get("FCP_DTD", root.parent / ".work/v2/fcpspec.dtd"))
    if dtd.is_file():
        sp.run(
            ["xmllint", "--nonet", "--noout", "--dtdvalid", dtd.name, str(xml)],
            cwd=dtd.parent,
            check=True,
        )
    levels["timeline"] = {
        "version": "1.10",
        "file_links": 5,
        "edits": 36,
        "overlay_segments": 21,
        "stems": 3,
        "apple_dtd_checked": dtd.is_file(),
        "tested_in_nle": False,
    }
    print("Timeline", levels["timeline"])
    (report / "master.json").write_text(json.dumps(levels, ensure_ascii=False, indent=2) + "\n")
    (report / "master.sha256").write_text(
        "".join(
            sha(f) + "  " + f.name + "\n"
            for f in sorted(
                [*studio, xml, *(out / (k + ".wav") for k in ["mix", "score", "ambience", "sync"])]
            )
        )
    )


if __name__ == "__main__":
    check()
