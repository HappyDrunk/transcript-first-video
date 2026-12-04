# transcript-first-video

[![gate](https://img.shields.io/github/actions/workflow/status/HappyDrunk/transcript-first-video/gate.yml?branch=main&label=gate)](https://github.com/HappyDrunk/transcript-first-video/actions/workflows/gate.yml)
[![MIT](https://img.shields.io/github/license/HappyDrunk/transcript-first-video)](LICENSE)
[![tag](https://img.shields.io/github/v/tag/HappyDrunk/transcript-first-video?label=tag)](https://github.com/HappyDrunk/transcript-first-video/tags)

[English](README.md) · **简体中文**

## 它做什么

把 YouTube 链接发给 Claude Code、Codex、Antigravity 或 Cursor。智能体会通读带时间戳的完整文稿，也可以用 OCR 识别画面中的幻灯片和图表。
它会写成一份有结构的学习笔记，每条说法都能追溯到逐字引文，交付前还会逐项核验。它不会从标题或简介猜视频内容。

## 真实成品与裸模型对比

这次盲测用的是下方这条 16:56 的视频，评审逐项对照字幕和原片画面核验两份笔记。用 Skill 生成的笔记记下了这里列出的图表精确数值。

| 方法 | 评审认定遗漏的画面细节 | 事实错误数 |
| --- | --- | --- |
| 裸模型 | **8** 项。笔记沿用口述，例如把微软和苹果的合计权重记为「接近 14%」，并笼统提到等权指数在 20 年间表现更好。 | 0 |
| `transcript-first-video` | **1** 项。笔记记下了 SPIVA 的数值和日期，漏掉了图表涵盖的 15 年时间跨度。 | **0** |

- **00:49 · SPIVA，截至 2023-06-30。** 大盘基金中，**92.19%** 跑输标普 500，**7.81%** 跑赢。
- **06:00 · 前十大持仓，截至 2024-01-31。** 合计占指数的 **31.26%**，其中微软 **7.26%**，苹果 **6.63%**。
- **15:20 · 20 年年化总回报，截至 2023-04-30。** 标普 500 等权指数为 **11.48%**，标普 500 为 **10.29%**。

全部 7 对盲测完整战绩（每对由 1 名评审核验，详见 [CHANGELOG.md](CHANGELOG.md)）：画面 OCR 生效的视频 **2 胜 0 平 0 负**（画面漏检 2 处 vs 裸模型 13 处），纯字幕或降级视频 **1 胜 1 平 3 负**（全口径 **3 胜 1 平 3 负**）。 [盲测原始数据与复算](evals/results/blind/)

> **Is the S&P 500 Too Concentrated?** · The Plain Bagel · 2024-03-01 · [原视频](https://www.youtube.com/watch?v=h6nHqwkZOZg)
>
> **先记住一句话**：买标普500并不等于完全被动、毫无偏向。你其实是在押美国大公司、尤其是少数科技巨头；集中度确实升高了，但讲者认为还没到危急程度，也可以改用更宽或等权的指数来调整这笔赌注。
>
> **画面图表实读节选（03:51–09:01）**：七巨头都在市值最大的前十名里，合计占标普500市值的28.6%，但按预期只贡献2024年指数盈利的19.5%。……前十大持仓只占指数成分公司数量的2%，却大约贡献了整个指数市值的三分之一，基本上是70年代以来最高的水平。截至2024年1月31日，前十大合计占31.26%；其中微软占7.26%，苹果占6.63%。……信息技术和通信这两个行业合计占38.4%，而全指数一共有11个行业类别。

你可以选择用中文、英文或中英文对照来写自己的笔记。

## 快速安装与使用

### 1. 安装整个仓库

```text
帮我安装这个 skill：https://github.com/HappyDrunk/transcript-first-video
```

手动安装时，用 `git clone` 克隆到表中的目录，保留文件夹名 `transcript-first-video`。以 Codex 为例，运行 `git clone https://github.com/HappyDrunk/transcript-first-video.git ~/.agents/skills/transcript-first-video`。

| 智能体 | 安装目录 | 触发话术 | 官方文档 |
| --- | --- | --- | --- |
| Claude Code | `~/.claude/skills/transcript-first-video` | `/transcript-first-video <YouTube URL>` | [技能](https://code.claude.com/docs/en/skills) |
| Codex | `~/.agents/skills/transcript-first-video` | `用 $transcript-first-video 通读 <YouTube URL>` | [技能](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) |
| Antigravity | `<workspace>/.agents/skills/transcript-first-video` 或 `~/.gemini/config/skills/transcript-first-video`。独立 IDE 也支持 `~/.gemini/antigravity/skills/transcript-first-video`。 | `用 transcript-first-video 通读 <YouTube URL>` | [技能](https://antigravity.google/docs/skills) |
| Cursor | 把仓库放在项目内，在 `.cursor/rules/*.mdc` 规则里引用 `SKILL.md`。 | `按项目里的 transcript-first-video 规则通读 <YouTube URL>` | [规则](https://cursor.com/docs/rules) |

### 2. 一键初始化与体检

在安装好的文件夹里运行这两条命令。

```sh
python scripts/setup.py
python scripts/install_check.py --doctor
```

`python scripts/setup.py` 默认安装完整版（约 434 MB，含字幕与画面 OCR，详见 [docs/screen-ocr.md](docs/screen-ocr.md)）；
仅需字幕可运行 `python scripts/setup.py --base-only`（约 38 MB），后续需要画面 OCR 时再跑完整命令补装。

### 3. 开始读视频

按表中的话术把 YouTube 链接发给智能体。首次运行时，智能体会询问笔记语言（`中文`、`英文`或`中英文对照`）和阅读深度（`plain` 通俗或 `concise` 精炼），并可保存这两项偏好。想跳过独立复核，可以要求使用**快读模式（`--fast`）**。

## 实测耗时

安装后，短视频实测快读约 3 分钟、正常模式约 8 分钟，幻灯片较多的长视频在云端容器冷启动时约 50–58 分钟，主要耗时在智能体写稿和复核。

| 模式 | 视频时长 | 安装 | 抓取 | 写稿与复核 | 总耗时 | 运行环境 / 日期 |
| --- | --- | --- | --- | --- | --- | --- |
| 快读（`--fast`，仅用字幕） | 2:22 (`x7X9w_GIm1s`) | 51.7s（仅首次运行） | 8.9s | 2m47s (166.9s) | **2m56s**（安装完成后计时为 175.8s） | Windows 11 / Python 3.13 / 2026-11-28 |
| 正常（`--require-review`，仅用字幕，含独立复核） | 2:22 (`x7X9w_GIm1s`) | 51.7s（仅首次运行） | 8.9s | 7m47s（466.6s，含独立复核） | **7m56s**（安装完成后计时为 475.5s） | Windows 11 / Python 3.13 / 2026-11-28 |
| 正常（云端容器冷启动，用 CPU 对整段视频做 OCR） | 12–17 min（幻灯片较多的视频） | 计入总耗时（冷启动） | 2.3–4.5 min（含 OCR） | ~45–53 min | **~50–58 min** | 隔离的 Linux 云端容器 / 2026-11-26 |

## 适用场景与已知边界

| 用本 Skill | 直接问裸模型 |
| --- | --- |
| 你要一份能对着引文和时间戳核查的学习笔记。 | 你只想快速了解大意，可以接受细节未经核实。 |
| 你要图表里的确切数字，或长视频里讲到的步骤和条件。 | 视频很短，你只关心它讲了什么。 |

- **只支持 YouTube。** X/Twitter 支持已冻结。
- 未配置 `ASR_BACKEND` 时，没有字幕的视频默认停止并打印本地语音转写指南。配置本地转写后可以继续。
- 画中画里的讲义可能漏识别，画面密集的现场编程也可能超出 CPU 时间预算。回退到纯字幕时，抓取步骤会给出提示，OCR 超时也会在阅读版里标明。
- 笔记优先保证事实可核查，行文未必有杂志文章那么流畅。
- 快读模式跳过独立复核，保留全部机械核验。

## 运行要求

- **Python ≥ 3.12**。
- **FFmpeg** 可选。装好画面识别依赖后，FFmpeg 可开启自动幻灯片和图表 OCR。没有 FFmpeg 时仍可用字幕生成笔记。
- **能运行本地脚本的智能体。** 独立复核需要子任务。不支持子任务时由智能体自行复核，笔记会标为「未经独立复核」。

## 开发者手动命令

<details>
<summary>手动安装依赖并运行脚本</summary>

先在仓库根目录创建并激活 `.venv`，这样即使系统 Python 报 `externally-managed-environment`（PEP 668），也可以在虚拟环境里安装。手动安装命令需要 pip ≥ 25.1。

```sh
python3 -m pip install --group base --group screen
```

在仓库根目录用 `.venv/bin/python` 执行下面四条命令，Windows 下换成 `.venv\Scripts\python.exe`。

```sh
.venv/bin/python scripts/youtube_host.py "https://www.youtube.com/watch?v=jNQXAC9IVRw" --out artifacts
# 先通读文稿，写好 selection.md 和 note.md，再执行核验。
.venv/bin/python scripts/verify_note.py --job artifacts/youtube_jNQXAC9IVRw --structure-only
.venv/bin/python scripts/verify_note.py --job artifacts/youtube_jNQXAC9IVRw --with-coverage
# 按 SKILL.md 的流程复核后，再渲染阅读版。
.venv/bin/python scripts/render_reading_note.py --require-review --task-dir artifacts/youtube_jNQXAC9IVRw --output-dir channel
```

正常交付用 `--require-review`，要跳过独立复核则换成 `--fast`。离线自检用 `bash scripts/smoke.sh`。

[命令参考](scripts/README.md) · [画面 OCR 配置与排查](docs/screen-ocr.md)（`TFV_SCREEN_MODE=auto/slides/nameplate/off`）

</details>

## 文档、实证与许可

- [技能工作流程](SKILL.md) · [笔记格式](references/delivery-format.md) · [写作范例](references/note-examples.md)
- [画面 OCR](docs/screen-ocr.md) · [脚本参考](scripts/README.md)
- [公开实跑记录](evals/results/live/) · [人工抽查](evals/results/spotcheck.md) · [幻觉复测回执](evals/results/hall_j_retest_receipt.md) · [机械抽查回执](evals/results/held_out_mechanical_receipt.md) · [盲测原始数据与复算](evals/results/blind/)
- [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)
- `evals/fixtures/delivery-examples/` 存放自动化测试用的测试夹具。
- [MIT](LICENSE) · Copyright (c) 2026 HappyDrunk
