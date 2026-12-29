# 重剪、换字、换声

[下载剪辑包](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-edit.zip) · 1920 × 1080，24 fps，Rec.709，48 kHz 双声道。解压后进入 `weizhou-edit`。如果只想拿无字底片重新加文案，可单独下载小得多的 [H.264 无字版](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-clean-1080p.mp4)。

## 直接用素材

在 `制作资产/剪辑母版` 里，以下文件全部从零秒开始，长度都是 24 秒。

| 文件 | 如何使用 |
|---|---|
| 涠洲岛.mov | ProRes 422 HQ，完整画面和声音，作为对照 |
| 涠洲岛-无字版.mov | ProRes 422 HQ，自带总混。换文案时只取这一层 |
| 弧线字幕.mov | ProRes 4444，直通 Alpha。已经渲染的透明字层，无法像文本框一样修改字形 |
| score.wav、ambience.wav、sync.wav | 音乐、环境、动作三个 24 位分轨。关闭视频内嵌声音，再将三条音轨在起点对齐，保持原增益 |
| mix.wav | 独立总混。使用时静音所有其他声音，避免相位叠加 |

## 重建剪辑工程

在解压后的 `weizhou-edit` 根目录执行。只需要 Python 3.12 标准库。

```sh
python3 v2/src/timeline.py
```

打开 `制作资产/剪辑母版/涠洲岛.fcpxml`。文件按当前位置写入五个本机素材路径，搬动文件夹后重跑同一命令。分享工程时让接收方自己生成 XML，可避免泄露电脑上的路径。

- FCPXML 1.10，36 段画面、21 段字层和 3 条声音。画面以无字母版为底，片内没有多余的动作余量。需要延长第 5 镜时，回到完整工程的 `v2/media/W05A/W05A.mp4` 重新取帧。
- 本项目验证过 [Apple 结构定义](https://developer.apple.com/documentation/professional-video-applications/document-type-definition)、链接、画面重合成和音轨重组。尚未在 Final Cut Pro 内实导。可用其他支持相应编解码器的软件手动叠放媒体。
- 若从完整工程重新执行 `./v2/render.sh studio`，剪辑母版与 XML 会直接在完整工程生成。公开剪辑包与完整工程可以独立解压。
