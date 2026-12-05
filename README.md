# transcript-first-video

[![gate](https://img.shields.io/github/actions/workflow/status/HappyDrunk/transcript-first-video/gate.yml?branch=main&label=gate)](https://github.com/HappyDrunk/transcript-first-video/actions/workflows/gate.yml)
[![MIT](https://img.shields.io/github/license/HappyDrunk/transcript-first-video)](LICENSE)
[![tag](https://img.shields.io/github/v/tag/HappyDrunk/transcript-first-video?label=tag)](https://github.com/HappyDrunk/transcript-first-video/tags)

**English** · [简体中文](README.zh-CN.md)

## What it does

Paste a YouTube link into Claude Code, Codex, Antigravity, or Cursor. Your agent reads the full timestamped transcript and, with optional OCR, reads on-screen slides and charts.
It writes a structured study note with every claim traceable to a verbatim quote and runs verification checks before delivery. It never guesses from the title or description.

## Real Output vs Bare Model

In a blind test on the 16:56 video below, the judge checked both notes against the captions and video frames. The skill note captured the exact chart figures shown here.

| Approach | On-screen details the judge counted as missed | Factual errors |
| --- | --- | --- |
| Bare model | **8**. It followed the spoken account, such as “nearly 14%” for Microsoft and Apple and a qualitative lead for equal weight over 20 years. | 0 |
| `transcript-first-video` | **1**. It recorded the SPIVA figures and date but omitted the chart’s 15-year window. | **0** |

- **00:49 · SPIVA, as of 2023-06-30.** **92.19%** of large-cap funds underperformed the S&P 500 and **7.81%** outperformed it.
- **06:00 · Top 10 holdings, as of 2024-01-31.** **31.26%** of the index, including Microsoft at **7.26%** and Apple at **6.63%**.
- **15:20 · 20-year annualized total return, as of 2023-04-30.** S&P 500 Equal Weight **11.48%**, S&P 500 **10.29%**.

Across all 7 blind-test pairs (single judge per pair, see [CHANGELOG.md](CHANGELOG.md)): **2W / 0T / 0L** when screen OCR fired (2 vs 13 missed screen details), **1W / 1T / 3L** on transcript-only or fallback videos (**3W / 1T / 3L** overall). [blind data & recompute](evals/results/blind/)

> **Is the S&P 500 Too Concentrated?** · The Plain Bagel · 2024-03-01 · [Watch the video](https://www.youtube.com/watch?v=h6nHqwkZOZg)
>
> **Takeaway (translated from the Chinese sample note).** Buying the S&P 500 gives you a tilt toward large U.S. companies, especially a handful of technology giants. Concentration has risen, though the presenter sees no immediate crisis. A broader or equal-weight index can change that exposure.
>
> **Chart-reading excerpt (03:51–09:01), summarized.** The Magnificent Seven were all in the top ten, accounted for 28.6% of index market value, and were expected to contribute 19.5% of 2024 index earnings. The ten represented about 2% of the companies and nearly a third of market value, close to the highest concentration since the 1970s. On January 31, 2024, they weighed 31.26%, including Microsoft at 7.26% and Apple at 6.63%. Information technology and communication services together accounted for 38.4% of the 11-sector index.

Choose Chinese, English, or bilingual output for your own notes.

## Quick Start

### 1. Install the whole repository

```text
Install this skill: https://github.com/HappyDrunk/transcript-first-video
```

If you’re installing by hand, use `git clone` with the destination in the table and keep the folder name `transcript-first-video`. For Codex, run `git clone https://github.com/HappyDrunk/transcript-first-video.git ~/.agents/skills/transcript-first-video`.

| Agent | Install directory | Trigger prompt | Official docs |
| --- | --- | --- | --- |
| Claude Code | `~/.claude/skills/transcript-first-video` | `/transcript-first-video <YouTube URL>` | [Skills](https://code.claude.com/docs/en/skills) |
| Codex | `~/.agents/skills/transcript-first-video` | `Use $transcript-first-video to read <YouTube URL>` | [Skills](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) |
| Antigravity | `<workspace>/.agents/skills/transcript-first-video` or `~/.gemini/config/skills/transcript-first-video`. The standalone IDE also supports `~/.gemini/antigravity/skills/transcript-first-video`. | `Use transcript-first-video to read <YouTube URL>` | [Skills](https://antigravity.google/docs/skills) |
| Cursor | Place the repository in your project and reference `SKILL.md` in a `.cursor/rules/*.mdc` rule. | `Follow the transcript-first-video project rule to read <YouTube URL>` | [Rules](https://cursor.com/docs/rules) |

### 2. Set up and check the installation

Run both commands from the installed folder.

```sh
python scripts/setup.py
python scripts/install_check.py --doctor
```

`python scripts/setup.py` installs the full set (~434 MB: captions + on-screen OCR, see [docs/screen-ocr.md](docs/screen-ocr.md)).
For captions only, run `python scripts/setup.py --base-only` (~38 MB); screen OCR stays off until you rerun the full setup.

### 3. Start reading a video

Paste a YouTube link using your agent’s trigger prompt. On the first run, the agent asks for your language (`中文`, `英文`, or `中英文对照`) and reading depth (`plain` or `concise`), and can save both choices. Ask for **fast mode (`--fast` / 快读)** to skip independent review.

## How Long It Takes

In our runs, a short video took about 3 minutes in fast mode or 8 minutes in normal mode after setup, and longer, slide-heavy videos took about 50–58 minutes in a cold cloud container, mostly for agent drafting and review.

| Mode | Video length | Install | Fetch | Draft and review | Total | Machine / date |
| --- | --- | --- | --- | --- | --- | --- |
| Fast (`--fast`, captions only) | 2:22 (`x7X9w_GIm1s`) | 51.7s (first run only) | 8.9s | 2m47s (166.9s) | **2m56s** (175.8s after install) | Windows 11 / Python 3.13 / 2026-11-28 |
| Normal (`--require-review`, independent review, captions only) | 2:22 (`x7X9w_GIm1s`) | 51.7s (first run only) | 8.9s | 7m47s (466.6s, includes independent review) | **7m56s** (475.5s after install) | Windows 11 / Python 3.13 / 2026-11-28 |
| Normal (full-video CPU OCR, cold cloud container) | 12–17 min (slide-heavy videos) | Included in total (cold start) | 2.3–4.5 min (includes OCR) | ~45–53 min | **~50–58 min** | Isolated Linux cloud container / 2026-11-26 |

## When to Use & Known Limits

| Use this skill | Ask a bare model |
| --- | --- |
| You need a study note with quotes and timestamps you can check. | You want a quick gist and can live with unverified details. |
| You need exact figures from charts or steps and conditions from a long video. | You have a short video and only need the main idea. |

- **YouTube only.** Other platforms are not fetched.
- When `ASR_BACKEND` is unset, videos without captions stop by default and print a setup guide for local speech recognition (ASR). Configure local ASR to proceed.
- Picture-in-picture slides can be missed, and dense live coding can exceed the CPU budget. The fetch step reports when it falls back to the transcript, and the reading note flags OCR timeouts.
- Notes prioritize verifiable accuracy over magazine-style prose.
- Fast mode skips independent review and keeps all mechanical checks.

## Requirements

- **Python ≥ 3.12.**
- **FFmpeg** is optional. It enables automatic slide and chart OCR with the screen dependencies installed. Without it, the skill uses the transcript.
- **An AI agent that can run local scripts.** Independent review uses a sub-task. Agents without sub-tasks self-review and mark the note `未经独立复核` (no independent review).

## Manual / Developer CLI

<details>
<summary>Install dependencies and run the scripts by hand</summary>

From the repo root, create and activate a `.venv`, so the install also works if system Python reports `externally-managed-environment` (PEP 668). The manual command needs pip ≥ 25.1.

```sh
python3 -m pip install --group base --group screen
```

From the repo root, use `.venv/bin/python` for the four commands below, or `.venv\Scripts\python.exe` on Windows.

```sh
.venv/bin/python scripts/youtube_host.py "https://www.youtube.com/watch?v=jNQXAC9IVRw" --out artifacts
# Read the transcript and write selection.md and note.md before checking.
.venv/bin/python scripts/verify_note.py --job artifacts/youtube_jNQXAC9IVRw --structure-only
.venv/bin/python scripts/verify_note.py --job artifacts/youtube_jNQXAC9IVRw --with-coverage
# Follow the review workflow in SKILL.md before rendering.
.venv/bin/python scripts/render_reading_note.py --require-review --task-dir artifacts/youtube_jNQXAC9IVRw --output-dir channel
```

Use `--require-review` for normal delivery or replace it with `--fast` to skip independent review. Run `bash scripts/smoke.sh` for an offline smoke check.

[CLI reference](scripts/README.md) · [Screen OCR setup and troubleshooting](docs/screen-ocr.md) (`TFV_SCREEN_MODE=auto/slides/nameplate/off`)

</details>

## Docs, Evidence & License

- [Skill workflow](SKILL.md) · [Note format](references/delivery-format.md) · [Writing examples](references/note-examples.md)
- [Screen OCR](docs/screen-ocr.md) · [Script reference](scripts/README.md)
- [Public run records](evals/results/live/) · [Human spot check](evals/results/spotcheck.md) · [Hallucination retest](evals/results/hall_j_retest_receipt.md) · [Mechanical held-out check](evals/results/held_out_mechanical_receipt.md) · [Blind evaluation & recompute](evals/results/blind/)
- [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)
- `evals/fixtures/delivery-examples/` contains test fixtures for automated checks.
- [MIT](LICENSE) · Copyright (c) 2026 HappyDrunk
