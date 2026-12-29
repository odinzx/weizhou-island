"""Stage only the assets for the Musein boards. No network calls or account metadata."""

import hashlib
import json
import re
import shutil
import subprocess as sp
import tempfile
from pathlib import Path

V = Path(__file__).resolve().parents[1]
R = V.parent
base = R / "制作资产/画布素材"
book = json.loads((V / "镜头档案.json").read_text())


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def put(board, fn, content):
    dest = base / board / fn
    dest.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, Path):
        if dest.exists():
            if sha(dest) != sha(content):
                raise FileExistsError(dest)
        else:
            shutil.copyfile(content, dest)
    else:
        assert not re.search(
            r"https?://|/Users/|access_token|task_id|api_key|\.receipt\.json", content, re.I
        ), fn
        payload = content.strip() + "\n"
        if dest.exists() and dest.read_text() != payload:
            raise FileExistsError(dest)
        if not dest.exists():
            dest.write_text(payload)


def video_hash(f):
    return sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-i",
            str(f),
            "-map",
            "0:v:0",
            "-an",
            "-c:v",
            "copy",
            "-f",
            "hash",
            "-hash",
            "sha256",
            "-",
        ]
    )


def silent(board, name, src):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / name
        sp.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-nostdin",
                "-i",
                str(src),
                "-map",
                "0:v:0",
                "-an",
                "-map_metadata",
                "-1",
                "-map_chapters",
                "-1",
                "-c:v",
                "copy",
                "-movflags",
                "+faststart",
                str(out),
            ],
            check=True,
        )
        streams = sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type",
                "-of",
                "csv=p=0",
                str(out),
            ]
        )
        assert streams.strip() == b"video" and video_hash(out) == video_hash(src)
        put(board, name, out)


for i, line in enumerate((V / "report/SHA256SUMS").read_text().splitlines(), 1):
    dig, name = line.split("  ")
    f = R / "交付/V2" / name
    assert sha(f) == dig
    n = {
        "涠洲岛.mp4": "01 涠洲岛 V2 正片.mp4",
        "涠洲岛-无字版.mp4": "02 涠洲岛 V2 无字版.mp4",
        "涠洲岛-36镜.jpg": "03 涠洲岛 V2 分镜.jpg",
        "涠洲岛-封面.jpg": "04 涠洲岛 V2 封面.jpg",
    }[name]
    put("03", n, f)
brief = """涠洲岛   /   火山留下一湾海
V2  ·  24 秒  ·  36 镜  ·  24 fps  ·  1920 × 1080

先看正片，再看无字版。关掉文字后，浪退下去，沙上留下的扇贝能不能把前面的火山和后面的海湾连在一起？

0—5.5 秒
灯塔在落满雾的山脊上亮起。火、浪、鱼群依次切入，来到鲸背。
5.5—12 秒
背鳍落到木刻小船的位置。船舷、撒网、斗笠、钟口，最后一滴水里藏着钟楼。手伸进来，掀起蒸笼。
12—20 秒
蟹壳变成火山崖。扇贝接北海贝雕，船从贝壳上驶进南湾。最后九镜压到 2.25 秒，鲸背又在白纸上出现。
20—24 秒
鼓声停住，红衣人提篮走过映着天空的潮池。

复用路径
03 看终剪与剪辑单。04、05 按镜号取底图、动作提示、原速试镜及入选帧。01 保存初版，02 保存最早的五组动作设想。同一镜的首帧和设想有时已经改变，以终剪记录为准。
影片与音乐均为 AI 辅助创作。地貌、建筑、动物和人物有艺术加工，画面不能作实拍凭证。

试镜记录
本次共 11 条，Kling 4.5 Preview 七条，每条 136 积分。MiniMax H3 四条，每条 144 积分。合计 1,528 积分。十条入选，W05B 留作备选。一条蒸汽素材服务两个镜头。试镜画面均已去掉模型附带的音轨，正片单独制作配乐、环境和动作声。下次使用时需重新核价。

下一部片
先写观众看完记住的一件事。再找贯穿剪辑的线索，轮廓、动作方向、色彩、光、视线或声音均可。只选最难的两三镜做短段验证，确认首尾帧都能接上前后镜，再扩展到全片。每次留好候选、费用、入选帧和取舍依据。"""
put("03", "05 导演手记与复用.txt", brief)


def take_range(t, n):
    u = next((u for u in t["used"] if u["shot"] == n), None)
    if not u:
        return "备选 · 未采用"
    return f"源帧 {u['first']}–{u['last']}，步长 {u['step']}，入片 {u['count']} 帧"


def pos(f):
    return f"{f // 24:02}.{f % 24:02}"


rows = [
    "涠洲岛 V2   /   逐镜剪辑单",
    "24 fps，时间为「秒.帧」。剪辑入点含，出点不含。素材帧从 0 数起，首尾均含。",
]
for s in book["shots"]:
    n = s["id"]
    topic = s["name"]
    line = f"S{n:02}   {pos(s['start'])} → {pos(s['end'])}   {topic}   /   {s['method']}"
    if s["text"]:
        line += f"   /   {s['text']}"
    if s["take"]:
        line += f"\n{s['take']}  " + take_range(book["takes"][s["take"]], n)
    rows.append(line + "\n" + s["note"])
put("03", "06 终剪逐镜剪辑单.txt", "\n\n".join(rows))
names = {
    1: "灯塔",
    2: "地火",
    3: "击浪",
    5: "鲸背",
    7: "船舷",
    8: "撒网",
    14: "揭笼",
    16: "火山崖",
    20: "退潮",
    36: "赶海人",
}
for n, name in names.items():
    s = book["shots"][n - 1]
    board = "04" if n <= 8 else "05"
    tag = f"W{n:02}"
    base_plate = s["sources"][0]
    put(board, f"{tag} {name} · 首帧.png", R / base_plate["path"])
    card = [f"{tag}   /   {s['name']}  ·  V2", s["note"]]
    if n == 14:
        card.append("S15   " + book["shots"][14]["note"])
    for code in s["options"]:
        t = book["takes"][code]
        params = t["params"]
        source = R / t["path"]
        assert sha(source) == t["sha256"] and t["source"] == base_plate["path"]
        use = "入选" if t["used"] else "备选"
        silent(board, code + " " + name + " · " + use + ".mp4", source)
        card.append(
            f"{code}   {use}   /   {t['name']}   /   {params['duration']} 秒   {params['resolution']}   {t['points']} 积分\n"
            f"{t['width']} × {t['height']}   {t['frames']} 帧   {int(t['fps'])} fps\n"
            + take_range(t, n)
        )
        if n == 14:
            card.append("S15   " + take_range(t, 15))
        card.append("动作提示词\n" + t["prompt"])
    card.extend(
        [
            "首帧提示词（最后一次制图或修图的原文，续做可直接沿用配套 PNG）\n" + base_plate["text"],
            "源帧从 0 开始，首尾均含。生成时关闭配音，原片节点只保留画面。下一次试镜另起编号，记录改动和实际消耗。",
        ]
    )
    put(board, f"{tag} {name} · 做法.txt", "\n\n".join(card))
for k in ["03", "04", "05"]:
    group = sorted(f for f in (base / k).iterdir() if f.is_file() and not f.name.startswith("."))
    print(k, len(group), "files", round(sum(p.stat().st_size for p in group) / 1024**2, 1), "MiB")
