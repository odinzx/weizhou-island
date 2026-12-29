# V2 · 火山留下一湾海

[制作复盘](制作复盘.md) · [36 镜](../docs/SHOTS.md) · [试镜账](试镜账.csv) · [分镜表](分镜表.csv) · [复现](../docs/REBUILD.md)

1. [sequence.py](src/sequence.py) 继承 V1 的镜头数据，确定源帧、逐帧位置和倍率，写出 [edit.json](edit.json)。
2. [main.swift](src/main.swift) 读取图像、视频帧和三维序列。[Stage](src/Stage.swift) 负责图层位置与几何，[tide](src/tide.metal) 与 [lenses](src/lenses.metal) 负责画面计算。
3. [mix.py](src/mix.py) 编排声音，[render.sh](render.sh) 输出影片或母版。[timeline.py](src/timeline.py) 可按实际媒体目录生成剪辑时间线。
4. [verify.sh](verify.sh) 启动解码回读、运动追踪、剪点检测和 Apple 播放验证。[catalog.py](src/catalog.py) 把 [候选](source/)、[底图提示](stills/)和取舍写入[镜头档案](镜头档案.json)。
5. [board 索引](../docs/boards/README.md) 记录制作历史。`tools/boards.py` 按保存的快照导出 5 张画布。`v2/src/boards.py` 只生成终剪的 03–05 号画布，供更新这部片时参考。

时间线从 0 帧开始，区间含入点不含出点。素材帧列表首尾都含。特别注意 W14A 在 S14 与 S15 采用两段不同的源帧，S15 只使用蒸汽。
