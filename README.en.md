# Weizhou Island · A Bay Left by Fire

[简体中文](README.md) · [Watch with sound and browse shots](https://odinzx.github.io/weizhou-island/) · [36 shot notes](docs/SHOTS.md) · [Downloads](https://github.com/odinzx/weizhou-island/releases/tag/v1.0.0) · [Agent entry](AGENTS.md)

[![24-second silent preview. A hill becomes a whale’s back and the brim of a woven hat.](showcase/arc.webp)](https://odinzx.github.io/weizhou-island/)

Follow the arc across the middle of the frame. Watch for the church tower reflected upside down in a drop of dew, then for a tiny carved boat that becomes a vessel on the bay.

A 24-second concept film about Weizhou Island, Beihai, Guangxi, made by Karma AI Studio. Inspired by [zahT3 / China](https://github.com/zahT3/china). The images are artistic reconstructions made with AI, 3D and procedural compositing. We created separate music and sound design.

Jump to [the whale](https://odinzx.github.io/weizhou-island/#S05), [the dewdrop](https://odinzx.github.io/weizhou-island/#S12) or [the final shot](https://odinzx.github.io/weizhou-island/#S36). Switch from 720p to 1080p in the player. [Viewer source](site/README.md) · [Share poster with QR code](showcase/share.jpg).

## Pick the smallest download that fits

- **Watch** the [1080p film](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-1080p.mp4) or [textless version](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-clean-1080p.mp4). For an interactive view, download the [self-contained HTML](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-review.html) and open it locally. It includes the 720p film, shot notes and prompts.
- **Try a new edit** with the [standalone toolkit](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-workflow.zip), about 30 MiB. It contains a 4:5 exercise with three clips, a still and a sound bed.
- **Rebuild** from the [full offline project](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-project.zip), about 0.5 GiB. This contains the source tree, both cuts, plates, sound, 3D renders, eleven silent motion takes and the multi-version review room.
- **Re-edit** the [ProRes bundle](https://github.com/odinzx/weizhou-island/releases/download/v1.0.0/weizhou-edit.zip), about 1.15 GiB, including clean video, a transparent title layer, stereo stems and an FCPXML generator. Run `python3 v2/src/timeline.py` inside the extracted bundle. Its structure and media links have been tested, import in Final Cut Pro remains unverified.

## Explore locally

```sh
git clone --depth 1 https://github.com/odinzx/weizhou-island.git
cd weizhou-island
python3 tools/project.py verify
python3 tools/project.py shot S05 --camera
python3 workflow/rough_cut.py examples/island.json out/first
python3 tools/project.py init ../my-film
```

Open `index.html` locally. Arrow keys change shots, comma and period step by frame, and L loops. Open `out/first/看片.html` for the four-shot exercise. The standard-library commands use Python 3.12. The rough cut also requires FFmpeg and FFprobe with H.264 and AAC support. A new project receives a blank brief, toolkit and sample plan. Supply your own media in its `media/` directory.

Full film rendering requires a Metal-capable Mac, Apple Swift, the macOS font STSongti-SC-Bold and the pinned Python dependencies. Inside a working copy of the full package, verify all media before rendering.

```sh
python3 tools/project.py verify --media
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r film/requirements.txt
zsh v2/render.sh both
zsh v2/verify.sh
```

The edit uses zero-based, end-exclusive timeline intervals at 24 fps. Source selections include both endpoints. S05 uses source frames 19–69 in steps of two, so the dorsal fin still lines up with the woodcut boat at the cut. S14 and S15 use consecutive sections of one take for a lid and a plume of steam. Across 36 shots, 10 of 11 generated takes were used, with 1,528 credits recorded. No generation, account or network is needed to work from the assets. Documentation and review UI are primarily in Chinese. The shot catalog includes the original prompts.

[MIT](LICENSE) covers code, documentation, prompts and templates. The supplied audiovisual assets use [CC BY-NC 4.0](MEDIA.md) to the extent of our rights. [Machine-readable project map](project.json) · [Shot data](v2/镜头档案.json) · [Methods](docs/PROCESS.md) · [Contributing](CONTRIBUTING.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="site/studio.svg">
  <img src="site/studio-ink.svg" width="166" alt="KARMA AI STUDIO">
</picture>
