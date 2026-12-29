# Agent entry · 涠洲岛

This is a published film and a reusable editing toolkit. Keep the reference cut intact when making another film. All essential commands below run locally. No account, model submission, or network call is required.

[在线放映页](https://odinzx.github.io/weizhou-island/) 的镜头地址为 `https://odinzx.github.io/weizhou-island/#S05`，将 05 改为 01–36 即可。命令 `shot` 返回对应的 `view_url`，便于在审片反馈里给出可点击依据。轻量克隆使用 `git clone --depth 1 https://github.com/odinzx/weizhou-island.git` 即可，无需获取单独的放映分支。

## 先判断任务

| 目标 | 最小读取范围 | 完成标志 |
|---|---|---|
| 解释作品 | [项目清单](project.json)、[制作复盘](v2/制作复盘.md)、[方法](docs/PROCESS.md) | 说清一处视觉选择、对应镜号和可验证依据 |
| 找某一镜 | 运行 `python3 tools/project.py shot S05` | 拿到提示词、备选、决定和相邻镜。需要逐帧相机时加 `--camera` |
| 迁移到新题材 | [开片单](workflow/开片单.md)、[工作流](workflow/README.md)、[迁移示例](docs/REUSE.md) | 在独立目录交出一份开片单、可播放试剪、选择理由与待验证项 |
| 精确重建 | [环境和复现](docs/REBUILD.md)、[媒体清单](docs/media.json) | 使用完整包校验素材，再对照解码帧、音轨和摘要 |
| 重剪、换字或换声音 | [剪辑包](docs/EDIT.md) | 校验素材链接、入出点和音轨，报告是否实际在剪辑软件导入 |

## 快速验证

在项目根目录执行。Python 3.12 可用，不安装 Python 包即可读取。

```sh
python3 tools/project.py verify
python3 tools/project.py search 蒸汽
python3 tools/project.py shot 15 --camera
python3 -m unittest discover -s tests
```

验收基准为 24 fps、576 帧、36 镜、11 条试镜、10 条采用、1,528 积分。五张制作画布有 53 个节点，公开映射在 [index.json](docs/boards/index.json)。Git 版是轻量版，引用的原尺寸文件在 [完整工程](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-project.zip)。先判断是否真的需要下载。轻量版验证中的 `full_media_checked: 0` 表示未检验原片。

## 数据如何对应

- [v2/镜头档案.json](v2/镜头档案.json) 是主索引。镜头 S05 对应数值 `id=5`。每镜含叙事、首帧来源、候选编号与前一版区间。候选用 `takes[编号]` 连接到提示、参数、实扣和源帧。
- [v2/edit.json](v2/edit.json) 是渲染输入。时间线从 0 计，`[start,end)`。源帧列表以实际帧号为准。每帧 `pin` 依次为归一化源弧顶 x、y、弯曲程度和缩放。相同试镜可以跨镜使用，费用按候选去重。
- [v2/src/sequence.py](v2/src/sequence.py) 生成剪辑表，[catalog.py](v2/src/catalog.py) 生成镜头档案。修改镜头数据后按[重建顺序](docs/REBUILD.md)更新衍生文件。机器可读指标在 [v2/report](v2/report/)，属于程序测量，不能代替观众反馈。
- `film/` 是初版，也是终剪的共享底图、三维序列和声音来源。需要同时保留。参考作品《China》不随仓库分发。

## 开一个新片

先运行 `python3 tools/project.py init ../new-film`。它创建新目录，复制工具、模板和 MIT 许可。使用自己的素材替换示例名。新片自行确定观众、题材、时长、比例、帧率、贯穿动作与预算。弧线、36 镜和 24 秒都是本片的创作选择。

按当前委托决定素材的上传、模型任务和对外分享。默认示例只读本地资料。`musein_budget.py --quote` 会发送提示词和参考图，`--dry-run` 也不等于离线。共享前删去私人回执、工作区地址、本地路径、客户信息与审片意见。代码与视听素材适用[不同许可](MEDIA.md)。
