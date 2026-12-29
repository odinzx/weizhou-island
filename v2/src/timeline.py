"""Write a Final Cut Pro XML 1.10 timeline with one editable cut per shot.
The picture clips contain no enabled audio. A single mix can be substituted for the stems.
"""

import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]


def secs(n):
    return str(Fraction(n, 24)) + "s"


def build(folder):
    folder = Path(folder).resolve()
    E = ET.SubElement
    doc = ET.Element("fcpxml", version="1.10")
    r = E(doc, "resources")
    E(
        r,
        "format",
        id="r1",
        name="FFVideoFormat1080p24",
        frameDuration="1/24s",
        width="1920",
        height="1080",
        colorSpace="1-1-1 (Rec. 709)",
    )
    tracks = [
        ("r2", "涠洲岛-无字版.mov", True, True),
        ("r3", "弧线字幕.mov", True, False),
        ("r4", "score.wav", False, True),
        ("r5", "ambience.wav", False, True),
        ("r6", "sync.wav", False, True),
    ]
    for uid, fn, video, sound in tracks:
        p = folder / fn
        assert p.is_file(), fn
        attrib = dict(id=uid, name=p.stem, start="0s", duration="24s")
        if video:
            attrib.update(hasVideo="1", format="r1", videoSources="1")
        if sound:
            attrib.update(hasAudio="1", audioSources="1", audioChannels="2", audioRate="48000")
        asset = E(r, "asset", attrib)
        E(asset, "media-rep", kind="original-media", src=p.as_uri())
    event = E(E(doc, "library"), "event", name="涠洲岛 · V2")
    project = E(event, "project", name="涠洲岛 · 火山留下一湾海")
    seq = E(
        project,
        "sequence",
        format="r1",
        duration="24s",
        tcStart="0s",
        tcFormat="NDF",
        audioLayout="stereo",
        audioRate="48k",
    )
    spine = E(seq, "spine")
    ed = json.loads((ROOT / "edit.json").read_text())
    for a in ed:
        start, end = a["start"], a["end"]
        attr = dict(
            name=f"S{a['id']:02}  {a['name']}",
            ref="r2",
            offset=secs(start),
            start=secs(start),
            duration=secs(end - start),
            srcEnable="video",
            format="r1",
        )
        clip = E(spine, "asset-clip", attr)
        if start == 0:
            for i, (uid, title, role) in enumerate(
                [
                    ("r4", "原创配乐", "music"),
                    ("r5", "环境声", "effects.环境声"),
                    ("r6", "动作声", "effects.动作声"),
                ]
            ):
                E(
                    clip,
                    "asset-clip",
                    ref=uid,
                    name=title,
                    lane=str(-i - 1),
                    offset="0s",
                    start="0s",
                    duration="24s",
                    srcEnable="audio",
                    audioRole=role,
                )
        if a["title"]:
            attr.update(ref="r3", name=a["title"], lane="1")
            E(clip, "asset-clip", attr)
    ET.indent(doc, space="  ")
    file = folder / "涠洲岛.fcpxml"
    file.write_bytes(
        b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'
        + ET.tostring(doc, encoding="utf-8")
        + b"\n"
    )
    check = ET.parse(file)
    for link in check.findall(".//media-rep"):
        assert Path(unquote(urlparse(link.get("src")).path)).is_file()
    primary = check.findall(".//spine/asset-clip")
    assert len(primary) == len(ed) and sum(Fraction(c.get("duration")[:-1]) for c in primary) == 24
    assert len(check.findall('.//asset-clip[@lane="1"]')) == sum(bool(a["title"]) for a in ed)
    assert len(check.findall('.//asset-clip[@srcEnable="audio"]')) == 3
    print("FCPXML", file.name, len(primary), "shots, 3 linked audio stems, all media present")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "制作资产/剪辑母版")
