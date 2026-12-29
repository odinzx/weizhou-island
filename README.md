# 涠洲岛

**火山留下一湾海**　·　24 秒，36 镜，一条弧线。

[▶ 在线看片](https://odinzx.github.io/weizhou-island/)　[逐镜手记](docs/SHOTS.md)　[下载素材](https://github.com/odinzx/weizhou-island/releases/tag/v1.0.0)　[Agent](AGENTS.md)　[English](README.en.md)

[![《涠洲岛》全片无声预览。灯塔下的山脊接到鲸背、斗笠和海湾，最后一位赶海人走过潮池。点开播放有声版。](showcase/arc.webp)](https://odinzx.github.io/weizhou-island/)

盯住画面中间那条弧线。它是灯塔下的山脊，是浮出海面的鲸背，转眼又成了渔民头上的斗笠。

第 10 秒，上一镜的钟楼倒悬在蕉叶的一滴露水里。第 14 秒，浪退下去，沙上留下一枚扇贝。顺着贝纹，贝雕上的小船就驶进了南湾。

这是 Karma AI Studio 为广西北海涠洲岛做的一支概念短片。我们把两版成片、逐镜提示词、11 条视频试镜、取舍依据、渲染代码和审片工具放在这里。图像为 AI 辅助创作与艺术重构。灵感来自 [zahT3 的《China》](https://github.com/zahT3/china)。

## 你想带走什么？

| 想做的事 | 建议入口 |
|---|---|
| 先看片 | [播放与逐镜浏览](https://odinzx.github.io/weizhou-island/) · [下载 1080p 正片](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-1080p.mp4) · [无字版](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-clean-1080p.mp4) · [36 镜大图](showcase/shots.jpg) |
| 看每一刀怎么剪 | [下载单文件审片台](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-review.html) · 约 12 MiB。保存后用桌面浏览器打开，可断网查看成片、36 镜和提示词 |
| 给自己的项目做一条 | [下载独立工作流包](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-workflow.zip) · 约 30 MiB。含开片单、预算检查、试剪、审片工具和一个三秒竖版练习 |
| 拆开整部片 | [完整工程包](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-project.zip) · 约 0.5 GiB。含代码、两版成片、试镜、底图、声音、三维序列和多版本审片台 |
| 用剪辑软件重剪 | [ProRes 剪辑包](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-edit.zip) · 约 1.15 GiB。无字底片、透明字幕、三分轨、总混和 [FCPXML 生成方法](docs/EDIT.md) |

**从视频号来的朋友**，想自己试一次，下载上面的工作流包就够了。先看 `README.md`，再动手改四帧。想分享给朋友，可以保存[带看片二维码的竖版海报](showcase/share.jpg)。

以上下载都能离线使用。工具代码按 [MIT](LICENSE) 开源，本片自带的视听素材按 [CC BY-NC 4.0](MEDIA.md) 分享。

## 一刀为什么落在这里

[![完整工程的离线审片台。第 5 镜鲸背，左侧是终剪，右侧是试镜和源帧范围。](showcase/review.jpg)](docs/SHOTS.md#s05)

**鲸背要给下一镜的小船留个位置。** 同一张首帧，我们做了两条动作。B 里的鲸潜得更深，A 在切出前还留着一枚背鳍。选了 A，第 158 帧一切，木刻小船正好落在背鳍附近。[看第 5 镜](https://odinzx.github.io/weizhou-island/#S05) · [两条提示词与选择](docs/SHOTS.md#s05)

**揭笼和蒸蟹共用一股热气。** 一次生成的前半段给手和蒸笼，后面 18 帧抽出蒸汽叠在蟹壳上。两个镜头，只记一笔试镜费。[看第 14 镜](https://odinzx.github.io/weizhou-island/#S14) · [源帧与合成](docs/SHOTS.md#s14)

**让最后四秒慢下来。** 片名前九镜只占 54 帧，最后一个镜头独占 96 帧。鼓声先停，海声还在，人走了几步，倒影跟着走。[两版节奏对照](v2/制作复盘.md)

[制作过程与模型分工](docs/PROCESS.md) · [36 镜提示词和导演手记](docs/SHOTS.md) · [试镜账](v2/试镜账.csv) · [五张制作画布](docs/boards/README.md) · [逐帧验证](docs/REBUILD.md)

## 从仓库开始

```sh
git clone --depth 1 https://github.com/odinzx/weizhou-island.git
cd weizhou-island
python3 tools/project.py verify
python3 tools/project.py shot S05 --camera
```

打开根目录的 **index.html** 即可离线看轻量版。切到第 5 镜，点「50.5% 线」，用方向键切镜，逗号和句号逐帧。完整工程里的 `制作资产/审片台-V2.html` 还能切换初版、无字版和原始试镜。

下面的四镜试剪只需 Python 3.12、FFmpeg 和 FFprobe。跑完打开 `out/first/看片.html`。想换题材，第二行会创建一个独立目录，只复制工作流与空白项目模板。

```sh
python3 workflow/rough_cut.py examples/island.json out/first
python3 tools/project.py init ../my-film
```

拍民宿可以用一道门打开的声音，拍手作可以用手指离开工具的那一刻。找得到下一镜的接点，就能换掉这部片的弧线。[换题材实操](docs/REUSE.md)

## 给开发者和 Agent

- [AGENTS.md](AGENTS.md) 按任务列出最小阅读路径和验收方式。[project.json](project.json) 给出版本、数据文件和 Release 清单。
- [workflow/](workflow/README.md) 是通用工具。[film/](film/README.md) 和 [v2/](v2/README.md) 是具体影片。完整重渲依赖 macOS、Swift 和 Metal。查镜头、试剪、做审片页不依赖这套渲染环境。
- 本次经 Musein 生成 11 条视频，选用 10 条，共 1,528 积分。底图与题字用 ImageGen，动态试镜用 Kling 4.5 Preview 和 MiniMax H3，声音用 Sound，三维用 Blender，代码与编排由 Codex 辅助。使用现成素材无需调用模型。
- 首次仓库发布为 **v1.0.0**，收录影片 **V1 与 V2**。Git 副本和 GitHub 自动生成的 Source code 压缩包都只含轻量媒体。需要离线重建请选择 [weizhou-project.zip](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-project.zip)。

[在线放映页源码](site/README.md) · [复现与校验](docs/REBUILD.md) · [版本记录](CHANGELOG.md) · [贡献](CONTRIBUTING.md) · [许可和署名](MEDIA.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="site/studio.svg">
  <img src="site/studio-ink.svg" width="166" alt="KARMA AI STUDIO">
</picture>
