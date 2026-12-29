# 用自己的素材拍下一支

先确定一个观众能复述的变化。比如，涠洲岛的水退下去，沙滩留下扇贝。镜头里真的发生了“留下”这件事，片名就有了落点。

## 五分钟试手

在仓库根目录运行。需要 Python 3.12、FFmpeg 和 FFprobe，FFmpeg 要能编码 H.264 和 AAC。

```sh
python3 workflow/rough_cut.py examples/island.json out/first
```

打开 `out/first/看片.html`。72 帧分成 20、18、18、16 帧，三个切点在 20、38、56。视频取自随仓库附带的 720p 预览，音轨是 3 秒独立海声。把 [island.json](../examples/island.json) 复制成 `examples/second.json`，将第二段改成 14 帧，第三段改成 22 帧。总长不变，浪提前 4 帧进来，观察熔岩是否已经开裂。

```sh
python3 workflow/rough_cut.py examples/second.json out/second
```

想试一次没有弧线的竖构图，取 [独立工作流包](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-workflow.zip)。它附带松手、撒网、揭笼、蟹壳的原始练习素材。打开包内的「README.md」即可开始。

## 脱离这部片

```sh
python3 tools/project.py init ../my-film
cd ../my-film
```

打开 `workflow/开片单.md`，填入观众、最后一幕、事实依据、授权和预算。将自己的素材放进 `media/`，对照 `plan.json` 修改镜名、文件名、帧数和画幅。示例是开门的三镜，引用的是待替换的文件名。

```sh
python3 workflow/rough_cut.py plan.json out/01
```

### 练习一　做一间民宿

| 镜头 | 观众看见什么 | 下一镜接哪儿 | 何时重做 |
|---|---|---|---|
| 01 | 门闩抬起，手指停住 | 清脆的一响 | 手指穿过金属 |
| 02 | 房门向右推，阳光沿地面展开 | 光线到达桌腿 | 开门方向与现场相反 |
| 03 | 光扫过一杯茶，蒸汽显现 | 屋外的人声进来 | 杯把或房间结构变形 |

真实经营场所先确认可用的实拍素材。房型、窗外景色、招牌文字都要忠于经营事实。环境声若属于现场录音，也要确认使用权。

### 练习二　做一件手作

拍下压、旋转、放手三个动作。将相邻剪点对准同一个受力点，先以原速看手的惯性，再决定是否抽帧。手指、工具或材料的相互遮挡出错时，换一条真实动作常比继续改提示词有效。

## 给另一个 Agent 的开工文本

> 先读仓库根目录的 AGENTS.md 和 project.json。我要为【题材】做一支给【观众】看的【时长与画幅】短片。请用我的素材另开项目，找一个本题材特有的动作、声音或形状，先交三镜试剪方案和预算。逐镜写入画、切出、下一镜接点和放弃条件。能离线验证的先验证，列明还缺哪些素材。没有获得本次任务授权前，先不上传或付费生成。

[工作流工具说明](../workflow/README.md) · [制作过程](PROCESS.md) · [代码和素材许可](../MEDIA.md)
