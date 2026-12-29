# 在线放映页

[在线观影](https://odinzx.github.io/weizhou-island/) · [分享第 5 镜](https://odinzx.github.io/weizhou-island/#S05)

静态前端，浏览器直接播放视频。使用本地图片与字体，不含跟踪、账号和第三方脚本。模型提示词来自 `v2/镜头档案.json`，36 个缩略图取自同一张带间距的分镜图。默认 720p，可切换到 1080p。高清片源采用 54.89 MiB 的原交付文件，单独保存在 gh-pages 分支。

从仓库根目录运行下面的命令。首次运行用一个新输出目录。只带 Git 副本时省略 `--master`，页面会自动收起高清切换按钮。

```sh
python3 tools/site.py out/site --master 交付/V2/涠洲岛.mp4
python3 -m http.server --bind 127.0.0.1 --directory out/site 8000
```

在浏览器中访问本机 8000 端口。在线页面按镜头分享，离线批注和对比审片请用[工程自带的审片台](../docs/REBUILD.md)。生成目录独立于个人工作区，只有放映资源、数据、署名与网页代码。
