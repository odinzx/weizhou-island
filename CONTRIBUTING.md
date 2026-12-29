# 一起改进这个项目

有三种反馈特别有用。

1. 在某台设备上某一镜没有按预期播放。请写下系统、浏览器或 FFmpeg 版本、镜号、复现命令和实际结果。
2. 把方法用到新题材后，一处原判断失效了。请写明原假设、最小试剪、观察和新选择。
3. 改进通用工具。尽量把案例参数留在影片目录，避免把 24 fps、36 镜或弧顶位置写进所有人的默认配置。

用 [Issues](https://github.com/odinzx/weizhou-island/issues) 讨论。示例请使用有权公开的素材。不要提交账户信息、任务回执原件、付费下载地址、个人批注、客户原片或带绝对路径的剪辑工程。提交前确认你有权按[项目许可](MEDIA.md)分享改动。

## 本地验证

```sh
python3 tools/project.py verify
python3 -m unittest discover -s tests -v
```

测试使用标准库，安装 FFmpeg 和 FFprobe 后会执行真实四镜试剪。修改浏览器交互时，另请离线打开 `index.html`，测试键盘换镜、单帧、意见导出和窄屏排版。修改 `workflow/room.html` 后运行 `python3 tools/build_showcase.py`。更新镜头档案后运行 `python3 tools/shot_notes.py`，注意检查生成的文件差异。

完整影片有单独的[重建与验收步骤](docs/REBUILD.md)。提交时附实际验证情况，注明缺少的环境。除非是在维护参考版本，请用自己的工作目录和新的片名。
