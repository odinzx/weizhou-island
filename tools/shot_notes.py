"""Write a human-readable shot list from the same catalog used by the viewer."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def render():
    book = json.loads((ROOT / "v2/镜头档案.json").read_text(encoding="utf8"))
    lines = [
        "# 36 镜逐镜手记",
        "",
        "[动态预览](https://odinzx.github.io/weizhou-island/) · [分镜大图](../showcase/shots.jpg) · [原始数据](../v2/镜头档案.json) · [试镜成本](../v2/试镜账.csv)",
        "",
        "按成片先后排列。时间码为分、秒、帧，24 fps，出点不含。试镜的源帧范围则包含末帧。可在本地审片页的网址末尾加 `#S05` 直达鲸背。",
        "",
        "![36 镜依次从左至右、从上至下](../showcase/shots.jpg)",
        "",
    ]
    for n, title in (
        (1, "岛的来处"),
        (6, "从海上回到岛上"),
        (16, "火山留下了什么"),
        (27, "最后九次闪回与片名"),
    ):
        stop = {1: 6, 6: 16, 16: 27, 27: 37}[n]
        lines.append(f"**{title}**　" + " · ".join(f"[{i:02}](#s{i:02})" for i in range(n, stop)))
        lines.append("")

    def stamp(f):
        return f"00:{f // 24:02}:{f % 24:02}"

    for s in book["shots"]:
        num = s["id"]
        lines.extend(
            [
                f'<a id="s{num:02}"></a>',
                "",
                f"### {num:02}　{s['name']}",
                "",
                f"`{stamp(s['start'])} → {stamp(s['end'])}`　{s['end'] - s['start']} 帧　·　{s['method']}　·　[看这一镜](https://odinzx.github.io/weizhou-island/#S{num:02})",
                "",
                s["note"],
                "",
            ]
        )
        if s["take"]:
            t = book["takes"][s["take"]]
            pick = next(k for k in t["used"] if k["shot"] == num)
            options = " · ".join(f"[{key}](../v2/source/{key}.json)" for key in s["options"])
            lines.extend(
                [
                    f"动作提示　{options}　·　采用 {s['take']} 的第 {pick['first']}–{pick['last']} 帧，步长 {pick['step']}。",
                    "",
                ]
            )
        for src in s["sources"]:
            path = src["path"]
            if not src["text"]:
                lines.extend([f"[查看实现](../{path})", ""])
        if any(t["text"] for t in s["sources"]):
            lines.extend(["<details>", "<summary>展开首帧、修图或题字提示词</summary>", ""])
            for src in s["sources"]:
                if src["text"]:
                    lines.extend(
                        [f"`{src['path']}`", "", "```text", src["text"].strip(), "```", ""]
                    )
            lines.extend(["</details>", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    (ROOT / "docs/SHOTS.md").write_text(render(), encoding="utf-8")
