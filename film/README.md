# V1 与共享素材

第一版先确认弧顶、景别和镜长。静帧上的光影、潮水、钟舌由代码计算，鱼群、罗盘和末镜的赶海人由 Blender 脚本生成。终剪仍从这个目录读取底图、声音和部分三维序列。

| 任务 | 打开 |
|---|---|
| 找第一轮底图、修图和声音提示 | [提示词](提示词.json) · [逐镜剪辑表](分镜表.csv) |
| 理解相机与轮廓 | [sequence.py](src/sequence.py) · [measure.py](src/measure.py) |
| 看图层实现 | [main.swift](src/main.swift) · [tide.metal](src/tide.metal) · [lenses.metal](src/lenses.metal) |
| 三维插镜 | [鱼群](src/shoal.py) · [罗盘](src/compass.py) · [赶海人](src/walker.py) |
| 声音和检查 | [mix.py](src/mix.py) · [解码结果](checks/readback.json) · [摘要](checks/SHA256SUMS) |

在完整工程内执行 `zsh film/render.sh both`。需要重新生成三维缓存时，请先读对应脚本顶部的环境和参数说明。罗盘程序依赖系统字体。已渲染的 PNG 序列随完整包提供。详见[环境和复现](../docs/REBUILD.md)。
