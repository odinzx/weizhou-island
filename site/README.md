# 在线放映页

[在线观影](https://odinzx.github.io/weizhou-island/) · [分享第 5 镜](https://odinzx.github.io/weizhou-island/#S05) · [保存微信分享图](https://odinzx.github.io/weizhou-island/share.jpg)

静态前端，浏览器直接播放视频。使用本地图片与字体，不含跟踪、账号和第三方脚本。模型提示词来自 `v2/镜头档案.json`，36 个缩略图取自同一张带间距的分镜图。默认 720p，可切换到 1080p。高清片源采用 54.89 MiB 的原交付文件，单独保存在 gh-pages 分支。

从仓库根目录运行下面的命令。首次运行用一个新输出目录。只带 Git 副本时省略 `--master`，页面会自动收起高清切换按钮。

```sh
python3 tools/site.py out/site --master 交付/V2/涠洲岛.mp4
python3 -m http.server --bind 127.0.0.1 --directory out/site 8000
```

在浏览器中访问本机 8000 端口。在线页面按镜头分享，离线批注和对比审片请用[工程自带的审片台](../docs/REBUILD.md)。生成目录独立于个人工作区，只有放映资源、数据、署名与网页代码。

[竖版分享图](../showcase/share.jpg)为 1080 × 1440。用桌面浏览器打开 [share.html](share.html)，以 1080 × 1440、像素比 1 导出即可重新排版。影片标题来自封面，八张缩略图引用分镜图。二维码 [screening.svg](screening.svg) 指向本片的放映页，复制模板时请一并更换二维码、页脚地址和署名。这个排版文件留在源码中，放映页不会加载它。

首次加载使用随源码提供的 `site/thumbs.jpg`。打开单镜手记时再请求原尺寸分镜图。脚本不可用时，浏览器保留原生播放控件。页尾可下载四镜练习和分享图。

## 工作室署名

《涠洲岛》使用 KARMA AI STUDIO「圆拱」双行组合。左侧印面与浏览器图标使用同一份金底朱印。字母已转为矢量轮廓，保持原比例即可。复用页面制作其他作品时，请同步更换署名、图标、分享图和文档中的标志，保留原项目的[来源与署名](../MEDIA.md)。

| 使用位置 | 文件 | 显示高度 |
| --- | --- | --- |
| 桌面、平板和分享图 | [米金双行](studio.svg) | 44、39、62 px |
| 宽度不超过 600 px 的手机 | [小尺寸双行](studio-small.svg) | 35 px，宽度不超过 366 px 时为 32 px |
| 中英文 README | [浅底墨色](studio-ink.svg) · [深底米金](studio.svg) | 约 40 px |
| 浏览器标签与主屏图标 | [朱印](mark.svg) · [触屏图标](touch-icon.png) | 随系统尺寸 |

## 分镜缩略图

如需更换分镜图，先保留六行六列和原间距，用下列命令生成半尺寸的索引图，再核对 `showcase/checksums.json` 中两张图的 SHA-256。常规构建无需执行这一步。

```sh
ffmpeg -i showcase/shots.jpg -vf scale=1450:820:flags=lanczos -q:v 6 -frames:v 1 -update 1 site/thumbs.jpg
```
