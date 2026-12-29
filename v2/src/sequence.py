"""Offline cut. All intervals [start,end). Camera coordinates refer to the full uncropped source.
Only global translations and a uniform lens scale are applied to the Musein rushes.
"""

import csv
import json
import os
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT.parent / ".work/v2/frames"
V1 = ROOT.parent / "film"
CUTS = [
    0,
    57,
    82,
    108,
    132,
    158,
    169,
    182,
    195,
    208,
    219,
    230,
    242,
    254,
    270,
    288,
    308,
    317,
    323,
    329,
    351,
    359,
    372,
    385,
    398,
    412,
    426,
    433,
    437,
    443,
    447,
    453,
    457,
    463,
    468,
    480,
    576,
]


def read(path):
    return json.loads(path.read_text())


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def pin(src, x, y, b, z0, z1, ink, name):
    return dict(src=src, x=x, y=y, bend=b, zin=z0, zout=z1, ink=ink, name=name)


# The original register is inherited only by unmodified shots.
overrides = {
    1: pin("01_lotus", 0.489, 0.525, 0.113, 1.096, 1.047, 0, "涠洲灯塔 · 晨雾"),
    2: pin("02_lava", 0.496, 0.500, 0.105, 1.044, 1.106, 0, "熔岩 · 地火"),
    3: pin("03_basalt", 0.477, 0.413, 0.125, 1.295, 1.236, 0, "浪击玄武岩"),
    4: pin("04_reef", 0.497, 0.503, 0.196, 1.022, 1.096, 0, "珊瑚礁与鱼群"),
    5: pin("05_surfacing", 0.467, 0.517, 0.147, 1.154, 1.147, 0, "鲸背 · 换气"),
    7: pin("07_prow", 0.510, 0.405, 0.175, 1.268, 1.256, 0, "松开船舷"),
    8: pin("08_net", 0.492, 0.410, 0.291, 1.346, 1.312, 0, "网坠打水"),
    9: pin("09_hat", 0.499, 0.319, 0.313, 1.619, 1.593, 0, "斗笠"),
    10: pin("10_bronze", 0.493, 0.538, 0.094, 1.106, 1.141, 0, "教堂的钟声"),
    11: pin("11_chapel", 0.453, 0.524, 0.155, 1.143, 1.115, 0, "盛塘 · 蕉林外的天主堂"),
    12: pin("12_frond", 0.479, 0.490, 0.150, 1.111, 1.198, 0, "蕉叶 · 露珠里倒悬的钟楼"),
    13: pin("13_awn", 0.465, 0.559, 0.352, 1.131, 1.147, 0, "早市的香蕉"),
    14: pin("14_steam", 0.506, 0.499, 0.112, 1.055, 1.135, 0, "揭笼"),
    15: pin("15_brocade", 0.492, 0.423, 0.349, 1.213, 1.291, 0, "蒸蟹 · 蟹壳上的蒸汽"),
    16: pin("16_headland", 0.506, 0.606, 0.155, 1.264, 1.282, -1, "鳄鱼山 · 浪击火山崖"),
    17: pin("17_strata", 0.489, 0.390, 0.194, 1.315, 1.376, 1, "滴水丹屏 · 火山岩层"),
    20: pin("20_shell", 0.592, 0.325, 1.645, 1.698, 1.642, -1, "退潮 · 留在沙上的扇贝"),
    21: pin("21_shell", 0.482, 0.2695, 0.337, 1.905, 1.963, 1, "扇贝的褶"),
    22: pin("22_carving", 0.498, 0.495, 0.130, 1.095, 1.036, 1, "北海贝雕 · 风帆"),
    23: pin("23_bay", 0.498, 0.420, 0.122, 1.215, 1.244, -1, "南湾 · 远眺"),
    24: pin("24_silver", 0.498, 0.502, 0.101, 1.119, 1.135, 1, "游鱼银鳞"),
    30: pin("30_glass", 0.5, 0.395, 0.394, 1.305, 1.326, 1, "彩窗"),
    33: pin("33_gyotaku", 0.500, 0.505, 0.139, 1.025, 1.025, -1, "鲸背 · 纸上回声"),
    34: pin("35_stars", 0.497, 0.339, 0.319, 1.529, 1.559, 1, "夜光海 · 浪花"),
    35: pin("35_harbor", 0.500, 0.397, 0.217, 1.337, 1.284, 1, "渔港 · 南湾灯火"),
    36: pin("36_mirror", 0.550, 0.585, 0.057, 1.248, 1.203, -1, "五彩滩 · 赶海人"),
}
# Source first frame, frame step, optional control points (output step, pin x, pin y).
# To change the speed, always select integer input frames.
TAKES = {
    1: ("W01A", 4, 1, []),
    2: ("W02A", 5, 1, []),
    3: ("W03A", 15, 1, []),
    5: (
        "W05A",
        19,
        2,
        [
            (0, 0.466, 0.518),
            (6, 0.469, 0.516),
            (10, 0.472, 0.519),
            (14, 0.475, 0.526),
            (19, 0.48, 0.539),
            (25, 0.485, 0.557),
        ],
    ),
    7: ("W07A", 33, 1, [(0, 0.510, 0.4065), (12, 0.510, 0.404)]),
    8: (
        "W08A",
        4,
        1,
        [
            (0, 0.492, 0.414),
            (2, 0.492, 0.419),
            (5, 0.492, 0.407),
            (8, 0.492, 0.398),
            (12, 0.492, 0.395),
        ],
    ),
    14: (
        "W14A",
        16,
        2,
        [
            (0, 0.507, 0.5),
            (4, 0.507, 0.494),
            (8, 0.507, 0.483),
            (10, 0.507, 0.496),
            (15, 0.506, 0.543),
        ],
    ),
    15: ("W14A", 48, 1, []),
    16: ("W16A", 13, 2, []),
    20: ("W20A", 0, 2, [(0, 0.592, 0.302), (4, 0.591, 0.325), (10, 0.593, 0.325)]),
    36: ("W36A", 14, 1, []),
}


def pull(a):
    name = a.get("take")
    if not name:
        return
    (path,) = sorted((ROOT / "media" / name).glob("*.mp4"))
    v = read(ROOT / "source" / f"{name}.receipt.json")
    if v["status"] != "succeeded" or v["take"] != name or path.name != name + ".mp4":
        raise ValueError(f"Invalid local take: {name}")
    details = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_streams",
                "-of",
                "json",
                str(path),
            ]
        )
    )["streams"][0]
    frames = a["frames"]
    w = details["width"]
    h = details["height"]
    assert (
        max(frames) < int(details["nb_frames"])
        and min(frames) >= 0
        and details["avg_frame_rate"] == "24/1"
    )
    a.update(width=w, height=h, video=str(path.relative_to(ROOT)), model=v["model_id"])
    start, step = frames[0], frames[1] - frames[0]
    import hashlib

    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != v["sha256"]:
        raise ValueError(
            f"Unexpected media for {name}. Check the media pack or update your new take record."
        )
    md = digest[:10]
    out = CACHE / f"{name}-{md}-{start}-{step}-{frames[-1]}.bgra"
    a["cache"] = str(Path("../.work/v2/frames") / out.name)
    expected = w * h * 4 * len(frames)
    if out.is_file() and out.stat().st_size == expected:
        return
    tmp = out.with_suffix(".part")
    filt = f"trim=start_frame={start}:end_frame={frames[-1] + 1}"
    if step > 1:
        filt += f",select=not(mod(n\\,{step}))"
    filt += ",scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int,format=bgra"
    sp.run(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-xerror",
            "-y",
            "-threads",
            "4",
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-an",
            "-sn",
            "-vf",
            filt,
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            str(tmp),
        ],
        check=True,
    )
    assert tmp.stat().st_size == expected
    tmp.replace(out)


def plan():
    ed = read(V1 / "edit.json")
    assert len(CUTS) == 37 and CUTS[0] == 0 and CUTS[-1] == 576
    for idx, a in enumerate(ed):
        n = idx + 1
        a.update(overrides.get(n, {}))
        start, end = CUTS[idx : idx + 2]
        count = end - start
        assert a["id"] == n and count >= 4
        a.update(
            start=start,
            end=end,
            title=(
                "涠洲岛"
                if n == 36
                else "一湾海"
                if n >= 23
                else "留下"
                if n >= 20
                else "火山"
                if n >= 16
                else ""
            ),
        )
        keys = []
        if n in TAKES:
            code, first, stride, keys = TAKES[n]
            a.update(take=code, frames=[first + stride * j for j in range(count)])
            if n == 16:
                a.update(
                    composite="在原始底图上按栈道和山石特征匹配视频，接回被自动裁掉的天空、两侧和少量海面",
                    path="stills/16_headland.png",
                )
            if n == 15:
                a.update(
                    composite="取第 14 镜后续蒸汽作辅助层，主画面为蟹壳静帧",
                    path="stills/15_brocade.png",
                )
        elif n not in (18, 26):
            choices = [ROOT / "stills", V1 / "plates"]
            path = next(
                p / (a["src"] + ".png") for p in choices if (p / (a["src"] + ".png")).exists()
            )
            a["path"] = os.path.relpath(path, ROOT)
        if not keys:
            keys = [(0, a["x"], a["y"])]
        at, X, Y = zip(*keys)
        x = np.interp(np.arange(count), at, X)
        y = np.interp(np.arange(count), at, Y)
        u = np.linspace(0, 1, count)
        if n == 36:
            u = 1 - (1 - u) ** 1.65
        z = a["zin"] * (1 - u) + a["zout"] * u
        for j, (px, py, s) in enumerate(zip(x, y, z)):
            required = max(0.505 / py, 0.495 / (1 - py), 0.5 / px, 0.5 / (1 - px))
            assert s >= required - 1e-6, (n, j, px, py, s, required)
        a["pin"] = np.stack((x, y, np.repeat(a["bend"], count), z), axis=-1).round(7).tolist()
    return ed


def build():
    CACHE.mkdir(parents=True, exist_ok=True)
    shots = plan()
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(pull, shots))
    dump(ROOT / "edit.json", shots)
    with (ROOT / "分镜表.csv").open("w", encoding="utf-8-sig") as fp:
        w = csv.writer(fp)
        w.writerow(
            [
                "镜号",
                "入点帧",
                "出点帧（不含）",
                "入点秒",
                "时长帧",
                "画面",
                "文字",
                "底图",
                "选片",
                "源起始帧",
                "源末帧（含）",
                "源步长",
                "首帧弧顶 X",
                "首帧弧顶 Y",
                "倍率入",
                "倍率出",
                "模型",
            ]
        )
        for a in shots:
            fr = a.get("frames", [])
            w.writerow(
                [
                    a["id"],
                    a["start"],
                    a["end"],
                    "%.4f" % (a["start"] / 24),
                    a["end"] - a["start"],
                    a["name"],
                    a["title"],
                    a["src"],
                    a.get("take", ""),
                    *([fr[0], fr[-1], fr[1] - fr[0]] if fr else ["", "", ""]),
                    *a["pin"][0][:2],
                    a["zin"],
                    a["zout"],
                    a.get("model", ""),
                ]
            )
    print("36 shots | 576 frames | video frames:", sum(len(a.get("frames", [])) for a in shots))


if __name__ == "__main__":
    build()
