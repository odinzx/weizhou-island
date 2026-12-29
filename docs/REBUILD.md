# 三种复现深度

## 1　普通 Git 副本就能做

解压仓库或克隆后，打开根目录 `index.html`。这是 720p、24 fps 的轻量审片页。选第 5 镜，点「50.5% 线」，切换两条鲸背提示词。用左右方向键换镜，逗号和句号逐帧，L 循环。浏览器能本地保存审片意见，也可以导出 JSON。部分浏览器会限制本地文件的存储或剪贴板，重要意见请手动导出。

命令从仓库根目录执行。前三行只需 Python 3.12 标准库，最后一行还需要能编码 H.264/AAC 的 FFmpeg 与 FFprobe。

```sh
python3 tools/project.py verify
python3 tools/project.py shot S05 --camera
python3 workflow/musein_budget.py v2/source --cap 1528
python3 workflow/rough_cut.py examples/island.json out/first
```

轻量版含本片全部剪辑决策、试镜提示、原始代码与小样。大型文件被放到 Release，直接在 Git 副本上重渲会缺素材。无需登录、生成、上传或访问模型。

## 2　完整工程，离线看两版

下载 [weizhou-project.zip](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-project.zip)。它自带同版代码，无须和原仓库合并。用系统解压工具或 Python 的 `zipfile` 保持 UTF-8 文件名。进入解压后的 `weizhou-island`，先校验，再做修改。

```sh
python3 tools/project.py verify --media
python3 tools/boards.py out/boards
```

第一条命令校验 [235 项媒体摘要](media.json) 以及镜头、取帧、提示词、画布和成本的一致性。第二条将 53 个节点按画布恢复到新目录，约需 290 MiB 额外空间。打开 `制作资产/审片台-V2.html`，可按同一镜号切换初版、终剪及无字版，并检查未剪入的动作。浏览器支持时可以直接从本地播放。根目录 `index.html` 仍是轻量版。

`film/` 保留初版的生成底图、提示、三维序列和声音，`v2/` 继承其中部分文件。视频试镜是已去掉自动音轨的画布版本，文件名用本片的 W 编号。每条记录中的 `take` 是公开编号，`sha256` 对应随包媒体。未公开私人任务回执、账户、临时下载地址与个人批注。

## 3　从源文件渲染

完整画面使用 Apple Metal、Swift、CoreText 与 macOS 的宋体 `STSongti-SC-Bold`。复核环境为 Apple Silicon、Python 3.12、Apple Swift 6.4.4、FFmpeg 9.0.1 和 FFprobe。请预留至少 10 GB 空间给帧缓存和母版。依赖安装可能联网，依赖就绪后的渲染完全离线。Blender 鱼群、罗盘和初版人物序列已随包附上，无需安装 Blender 或重新请求生成。

**在完整工程的工作副本内运行**。默认覆盖同名交付和报告。保留下载包作基准。Python 环境可用 uv 配置，也可自行建 venv 安装同一组固定版本。

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r film/requirements.txt
zsh v2/render.sh both
zsh v2/verify.sh
```

`main` 只出正片，`clean` 只出无字版。`both` 同时出两版、封面与分镜图，完整复核需要两版。要同时获得 ProRes 和三条声音分轨，用下列命令。

```sh
zsh v2/render.sh studio
zsh v2/verify.sh studio
```

如在本机已有 Apple FCPXML 1.10 DTD，可给验证命令设置 `FCP_DTD` 为该文件的绝对路径，否则 XML 结构定义这一项标为跳过。剪辑程序实导状态见 [剪辑说明](EDIT.md)。想重建初版，可运行 `zsh film/render.sh both` 和 `zsh film/verify.sh`。

### 校验标准

同一机器、同一环境下的两版分别与原始交付比对。实践中更换编码器、系统字体、GPU 或库版本可能改变字节。此时还要核对画面、真实切点和声音数据。

- 36 镜，576 帧，35 次切换，末镜从第 480 帧开始。原始导出的 H.264 文件各含 36 个关键帧，逐镜时长见 [CSV](../v2/分镜表.csv)。
- [解码回读](../v2/report/readback.json) 检查两个版本的画面、音频、硬切和弧顶。参考测量为 −15.24 LUFS、−2.05 dBTP。108 个轮廓抽样点距参考线的绝对误差中位数为 1.58 像素。
- [母版复核](../v2/report/master.json) 检查画面叠回与声音相加。三条 24 位分轨求和与总混的最大绝对采样误差约为 2.38 × 10⁻⁷。
- 复核会更新本地报告。比较原版字节时，用未改动副本中的 [终剪校验表](../v2/report/SHA256SUMS) 与 [初版校验表](../film/checks/SHA256SUMS)。在重渲前使用 `python3 tools/project.py verify --media`，重渲后再执行一次，亦可和打包时固定的摘要比较。

### 更新衍生资料

调整镜长、编号、镜头来源或选片决定后，先核对 [剪辑程序](../v2/src/sequence.py) 与 [镜头说明](../v2/src/catalog.py)，再渲染、复核并依次生成。

```sh
.venv/bin/python v2/src/review_takes.py
.venv/bin/python v2/src/catalog.py
.venv/bin/python workflow/build_room.py v2/镜头档案.json 制作资产/审片台-V2.html
.venv/bin/python tools/shot_notes.py
.venv/bin/python tools/build_showcase.py
```

轻量版读取 `showcase/film.mp4` 和 `showcase/shots.jpg`。画面有改动时需另行更新这两份代理文件和媒体摘要。生成便携页可用 `python3 tools/build_showcase.py --standalone out/review.html`，目标目录应已存在且输出文件名应未占用。跨题材使用请直接从[三镜模板](REUSE.md)开始。
