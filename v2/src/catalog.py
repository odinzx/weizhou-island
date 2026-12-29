"""Assemble an offline project index. No account data, signed URLs or upload calls."""

import csv
import json
from pathlib import Path

V = Path(__file__).resolve().parents[1]
ROOT = V.parent


def read(path):
    return json.loads((ROOT / path).read_text())


def save(path, data):
    (ROOT / path).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


notes = """塔顶瞭望台压在日轮前。用前 2 秒多等灯闪一次，让雾层、日轮和飞鸟分开走。后段太阳会顶出画面，提前离场。
黑色熔壳要先开裂，再看见下面发亮的熔体。取拱起的开头，避开后段铺满全屏的橙色。
把浪的起点放在切入几帧之后。石头稳住，白沫从背后翻过来，下一镜才像沉入水下。
鱼在上层游，珊瑚在下层受光。银鱼近处转身和尾鳍的摆动来自三维序列，水下气泡先于镜头进来。
同图对拍。A 的鳍向左移，水膜顺着背部走，出画前仍有一道完整的背。B 下潜更彻底，后段弧顶和鳍分得太远。选 A，留 B 供需要完整下潜的片子使用。
小船落在刚才背鳍的位置，红日回应灯塔。留住纸的纤维和木刻刀痕，只做轻微着墨。
切入时手仍压着船舷，随后松开。取手离开画面之前的一段，让下一次撒网接住这股力。
看网坠落水处的白色细浪。选择网仍然通红、能辨认网眼的十几帧，避开后段浸透变暗。
红网接到斗笠上放射状的竹篾。保留短暂停顿，让眼睛看清纹理。
钟口的明暗交界接住帽檐。钟舌碰撞后荡开，钟的余音先带出下一镜。
火山石墙是中线，蕉林与教堂分别给后两镜埋下线索。光只从叶缝进入。
折射取自上一镜钟楼，放大后才看得见倒立的屋顶与十字架。露珠沿弯曲叶缘滚动。
让叶上的水滴接到香蕉皮的小水珠，右边的拇指再接揭盖的手。放弃过于整齐的一排香蕉。
取提环受力、盖子离开、热气冲出来的连续动作。盖沿暂时离开中线，下一道弧由蟹壳接住。
前镜用到源帧 46，源帧 48 起的热气继续透过蟹壳近景。两镜共用一次生成。
红蟹壳切到红色火山岩，从极近到极远。模型裁掉了原图四周，按石壁和栈道匹配回原图，留住很小的红衣人。
顺着岸边横向岩层切近。线索从地貌转到一层层堆积的时间。
六帧里把岩层翻成版画剖面，给下一镜留出足够的冷暖反差。纹理由程序绘制。
切回一块黑色熔岩。保留高光中的凹凸面，提示它和开头的熔体是同一种物质。
文案第一次落在动作的结果上。水要退，扇贝要留，泡沫消失后仍有湿沙。
扇贝的边缘有几个峰。只让最中间的一瓣接到上一镜的壳顶，不把天然波纹压平。
扇贝的色泽接入北海贝雕意象。微小的帆船对应前面的木刻船，下一剪回到真实尺度的海湾。
贝壳上的小船变成南湾里的渔船。由此进入最后一段加速。
镜头回到近处的银鳞，以短暂扫光带出刺绣的丝线。
红色绣地和海水纹回到手作。留出静止一瞬，给下一镜的旋转做准备。
独立建模的罗盘，指向北的字母和刻度同步转动。只使用实际渲染的 14 帧。
三角梅的花脉替代刻线。玫红与天空让眼睛休息片刻。
仙人掌上的刺在四帧内扫过，给橙黄色浮球留出节拍位置。
绳结接住仙人掌边缘的小尖刺。终剪把这一刀往前移一帧，对齐拨弦。
借彩窗的铅条把视线引向透镜，照应前面的教堂。这是艺术化细节。
灯塔的层层透镜回应开场。控制反光强度，避免盖住字。
太阳回到一开始的橙红色，这次只留四帧。
鲸背从海面回到一张白纸上。让镰形背鳍再出现一次，明纸紧接深色的夜光浪。
海里的冷光闪一下。近处一团浪花，下一剪是远处整座渔港。
一线金色渔火围成湾，呼应火山熔体。多停几帧让尺度变大，随末次击鼓切走。
最后四秒只留小幅收镜和赶海人走路。看脚、提篮和倒影是否同向。片名留一笔中文题字，末尾听见海。""".splitlines()
assert len(notes) == 36


def catalog():
    film = read("v2/edit.json")
    base = read("film/edit.json")
    images = read("film/提示词.json")
    takes = read("v2/report/takes.json")
    for t in takes:
        p = read("v2/source/" + t["code"] + ".json")
        t.update(
            path="v2/" + t["src"], prompt=p["prompt"], source=p["images"][0], params=p["params"]
        )
        t["name"] = {"kling-v4.5-preview": "Kling 4.5 Preview", "minimax-h3": "MiniMax H3"}[
            t["model"]
        ]
        t["used"] = [
            dict(
                shot=s["id"],
                first=s["frames"][0],
                last=s["frames"][-1],
                step=s["frames"][1] - s["frames"][0],
                count=len(s["frames"]),
            )
            for s in film
            if s.get("take") == t["code"]
        ]
        assert (ROOT / t["path"]).is_file() and (ROOT / t["source"]).is_file()
    lookup = {t["code"]: t for t in takes}
    cards = []
    for a, old, note in zip(film, base, notes):
        i = a["id"]
        code = a.get("take")
        front = (
            lookup[code]["source"]
            if code and i != 15
            else str((V / a["path"]).resolve().relative_to(ROOT))
            if a.get("path")
            else ""
        )
        sources = []
        if front:
            path = ROOT / front
            while path:
                key = path.stem
                info = (
                    images["images"].get(key)
                    if path.parent.name != "stills"
                    else path.with_suffix(".txt").read_text().strip()
                )
                assert info and path.is_file(), path
                sources.append(dict(path=str(path.relative_to(ROOT)), text=info))
                if path.parent.name == "stills":
                    earlier = {"16_headland": "16_red", "13_awn": "13_fingers"}.get(key)
                    path = path.parent / (earlier + ".png") if earlier else None
                else:
                    earlier = images["imageSources"].get(key)
                    path = ROOT / "film/alternates" / (earlier + ".png") if earlier else None
        if i == 36:
            sources.append(dict(path="film/plates/title.png", text=images["images"]["title"]))
        tools = {
            4: "film/src/shoal.py",
            10: "v2/src/lenses.metal",
            12: "v2/src/lenses.metal",
            18: "v2/src/tide.metal",
            26: "film/src/compass.py",
        }
        if i in tools:
            sources.append(dict(path=tools[i], text=""))
        method = (
            "生成视频"
            if code
            else (
                "三维"
                if i in [4, 26]
                else "光学模拟"
                if i in [10, 12]
                else "程序绘制"
                if i == 18
                else "静帧与灯光"
            )
        )
        if code:
            method = lookup[code]["name"] if i != 15 else "视频蒸汽合成"
        cards.append(
            dict(
                id=i,
                name=a["name"],
                text=a["title"],
                start=a["start"],
                end=a["end"],
                note=note,
                method=method,
                previous=[old["start"], old["end"]],
                previousName=old["name"],
                take=code,
                options=[code] + (["W05B"] if i == 5 else []) if code else [],
                sources=sources,
            )
        )
    bank = dict(
        title="涠洲岛",
        subtitle="火山留下一湾海",
        version="V2",
        id="wz-arc-v2",
        fps=24,
        frames=576,
        main="交付/V2/涠洲岛.mp4",
        clean="交付/V2/涠洲岛-无字版.mp4",
        previous="交付/涠洲岛.mp4",
        sheet="交付/V2/涠洲岛-36镜.jpg",
        grid=[6, 6, 480, 270, 4],
        guide=0.505,
        aspect=[16, 9],
        shots=cards,
        takes=lookup,
    )
    save("v2/镜头档案.json", bank)
    with (V / "试镜账.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            ["试镜号", "模型", "积分", "源帧数", "实际像素", "采用区间（首尾均含）", "素材", "判断"]
        )
        for t in takes:
            used = (
                "、".join(
                    f"S{k['shot']:02d} 帧 {k['first']}–{k['last']} 步长 {k['step']}"
                    for k in t["used"]
                )
                or "备选"
            )
            w.writerow(
                [
                    t["code"],
                    t["name"],
                    t["points"],
                    t["frames"],
                    f"{t['width']}×{t['height']}",
                    used,
                    t["path"],
                    notes[int(t["code"][1:3]) - 1],
                ]
            )
    assert len(takes) == 11 and len(lookup) == 11
    print(
        "Catalog",
        len(cards),
        "shots",
        sum(t["points"] for t in takes),
        "credits",
        sum(sum(k["count"] for k in t["used"]) for t in takes),
        "frames with model video",
    )


if __name__ == "__main__":
    catalog()
