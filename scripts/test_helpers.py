"""Shared sample notes, task builders, and documentation checks for the tests."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WRITER_REQUIRED = ("SKILL.md", "references/delivery-format.md", "references/rules.md")
WRITER_BUDGET_BYTES = 30_720
REVIEW_BUDGET_BYTES = 8_192


def read_text(relative: str | Path) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def h2_section(document: str, heading: str) -> str:
    lines = document.splitlines(keepends=True)
    in_fence = False
    start = None
    for index, line in enumerate(lines):
        if line.startswith("```"):
            in_fence = not in_fence
        if in_fence:
            continue
        if start is None:
            if line.rstrip("\n") == heading:
                start = index
        elif line.startswith("## "):
            return "".join(lines[start:index])
    return "" if start is None else "".join(lines[start:])


def doc_bytes(paths: Iterable[str | Path]) -> int:
    return sum((ROOT / relative).stat().st_size for relative in paths)


FIXTURES = ROOT / "evals" / "fixtures"
EN_TRANSCRIPT = (FIXTURES / "usable_en_timed_transcript.txt").read_text(encoding="utf-8")
EN_NOTE = (FIXTURES / "usable_en_note.md").read_text(encoding="utf-8").replace(
    "evals/fixtures/usable_en_timed_transcript.txt", "transcript.txt"
)
SCREEN_LINE = "[01:44][画面] mattpocock/skills"
SCREEN_NOTE = EN_NOTE.replace(
    "## 翻车或别用\n", "画面给出了仓库路径。 ⏱ 01:44\n\n## 翻车或别用\n", 1,
) + f"> {SCREEN_LINE}\n"


def with_screen(note: str, claim: str, *quotes: str) -> str:
    note = note.replace("## 翻车或别用\n", f"{claim}\n\n## 翻车或别用\n", 1)
    return note + "".join(f"> {line}\n" for line in quotes)


FRONTMATTER = """\
---
title: 整理种子盒
source: https://example.invalid/videos/seed-box
channel: 合成园艺课堂
published: 2026-04-08
type: 访谈
caption_kind: auto
skill_version: fixture
transcript_path: transcript.txt
tags: [video-note]
---
"""
QUOTES = (
    ("00:20", "Write the planting month on the outside of each seed pouches envelope before putting it away."),
    ("16:10", "Open the storage drawer at 08:30 and move the damp envelopes to a dry shelf before sorting."),
    ("34:25", "Put the envelopes with faded labels on a separate tray so nobody has to guess what they contain."),
    ("01:00:07", "Leave enough room between the dividers to pull out a packet without disturbing the row behind it."),
)
READING_TRANSCRIPT = (
    "[00:00] Thank you for helping me find the entrance to the building this morning.\n"
    + "".join(f"[{stamp}] {speech}\n" for stamp, speech in QUOTES)
    + "[01:00:25] The coffee table outside the meeting room is open to everyone after the recording.\n"
)
SELECTION = """\
00:00–00:20 | 开场问候 | 略 | 和种子保存无关
00:20–16:10 | 标注月份 | 留 | 可以按种植时间找出信封
16:10–34:25 | 处理潮气 | 留 | 先把潮信封移开再分拣
34:25–01:00:07 | 隔离褪色标签 | 留 | 分开放就不用猜信封内容
01:00:07–01:00:25 | 留出间距 | 留 | 取走一包不会碰倒后排
01:00:25–01:01:00 | 会后提醒 | 略 | 茶水位置与保存方法无关
"""
READING_NOTE = FRONTMATTER + """
## 先记住一句话

收好种子前，先写清月份，把发潮的信封另放。

## 这场在谈什么、谁

合成园艺课堂在 2026-04-08 聊怎样收种子，适合家里已经有种子盒的人。

## 话题

### 先做标记 ⏱ 00:20

讲者会在信封外面  写下播种月份，免得打开信封才知道要找什么。
收起来以前先看标签。 ⏱ 00:25

> [!note] 术语：种子袋（seed pouch／seed envelope）
> 用来收纳种子的纸袋。
> 外面可以写播种月份。 （Claude 补充，非视频内容）

> [!warning] 字幕更正
> 字幕写作 `seed pouches`，实为 `seed pouch`。
> 合成字幕的单复数需更正。

3. 08:30 打开抽屉。  ⏱ 16:15
7. 把潮信封移到**干燥搁板**，再分拣。 ⏱ 16:10

### 分开放

- 把褪色标签的信封放在单独的托盘里。 ⏱ 34:25

### 取用时留点余量

隔板之间留点空间，抽走种子袋时才不会碰到后排。 ⏱ 01:00:07

## 意见不一致的地方

不适用(文稿中未出现意见分歧)。

## 可复用做法

本节没有补充中间部分之外的情况

把潮信封移到干燥处，等其他信封都分好再处理。 ⏱ 16:10

## 翻车或别用

本节没有补充中间部分之外的情况。

## 今天立刻动手一步

拿出一个信封，在外面写上播种月份。（改写讲者做法） ⏱ 00:20 ⏱ 16:10

本文略去｜开场问候（00:00–00:20）、会后提醒（01:00:25–01:01:00）

## 原文依据
""" + "".join(f"> [{stamp}] {speech}\n" for stamp, speech in QUOTES)


def write_job(job: Path) -> None:
    job.mkdir()
    (job / "note.md").write_bytes(READING_NOTE.encode("utf-8"))
    (job / "transcript.txt").write_bytes(READING_TRANSCRIPT.encode("utf-8"))
    (job / "selection.md").write_bytes(SELECTION.encode("utf-8"))
    (job / "status.json").write_text(
        json.dumps({"status": "transcript_ready", "expected_lang": "en", "duration_seconds": 3660}),
        encoding="utf-8",
    )


def make_reading_note(
    middle: str,
    *,
    omission: str | None = "本文略去｜无",
    evidence: str = "> [00:20] Write the planting month on the outside of each seed pouches envelope before putting it away.\n",
) -> str:
    parts = [
        FRONTMATTER.rstrip("\n"),
        "## 先记住一句话\n\n先做标记再存放。",
        "## 这场在谈什么、谁\n\n合成园艺课堂讲解种子收纳。",
        middle.strip("\n"),
        "## 今天立刻动手一步\n\n写下播种月份。 ⏱ 00:20",
    ]
    if omission is not None:
        parts.append(omission)
    parts.append("## 原文依据\n" + evidence)
    return "\n\n".join(parts)


ARCS = [
    (30, "Export the overnight file before the standup meeting starts today."),
    (90, "Name the owner of that file before anyone else opens the folder."),
    (150, "Keep one backup copy on the side desk and do not mail the original."),
    (330, "Delete the duplicate tab before the email goes to the whole team."),
    (420, "Stop adding columns once the sheet already answers the question."),
    (630, "Stop the feed when the soil stayed wet for three full days."),
    (720, "Mark the pot that stayed wet so the next watering skips it."),
    (930, "Write the limit down before the next person opens the shared board."),
    (1020, "Read the limit aloud once before the group leaves the room."),
    (1140, "Close the board only after the limit is written where people look."),
]
DURATION = 1200
NO_ADDITIONAL_CASE = "本节没有补充中间部分之外的情况。"
FRONT = """---
title: 合成示例
source: https://example.invalid/videos/fixture
channel: 合成课堂
published: 2026-01-01
type: {kind}
caption_kind: manual
skill_version: fixture
transcript_path: {path}
tags: [video-note]
---"""


def clock(stamp: int) -> str:
    return f"{stamp // 60:02d}:{stamp % 60:02d}"


def transcript(rows: list[tuple[int, str]]) -> str:
    return "".join(f"[{clock(stamp)}] {speech}\n" for stamp, speech in rows)


def selection(duration: int, boundaries: list[int], omitted_from: int | None = None) -> str:
    return "".join(
        f"{clock(start)}–{clock(end)} | 内容 | "
        f"{'略' if omitted_from is not None and start >= omitted_from else '留'} | 供核对素材取舍\n"
        for start, end in zip(boundaries, [*boundaries[1:], duration], strict=True)
    )


def article(
    middle: str,
    rows: list[tuple[int, str]],
    *,
    kind: str = "讲座",
    lead: str = "先检查方法，再记录结果。",
    action: str = "检查状态后写下结果。（改写讲者做法） ⏱ 00:30",
    omitted: str = "无",
    path: str = "transcript.txt",
) -> str:
    evidence = "".join(f"> [{clock(stamp)}] {speech}\n" for stamp, speech in rows)
    return (
        f"{FRONT.format(kind=kind, path=path)}\n\n"
        f"## 先记住一句话\n\n{lead}\n\n"
        "## 这场在谈什么、谁\n\n讲者介绍操作顺序。\n\n"
        f"{middle.rstrip()}\n\n"
        f"## 可复用做法\n\n{NO_ADDITIONAL_CASE}\n\n"
        f"## 翻车或别用\n\n{NO_ADDITIONAL_CASE}\n\n"
        f"## 今天立刻动手一步\n\n{action}\n\n"
        f"本文略去｜{omitted}\n\n## 原文依据\n{evidence}"
    )


def write_coverage_job(
    job: Path, note: str, transcript: str, selection: str | None, duration: int | None,
) -> Path:
    job.mkdir(parents=True)
    (job / "transcript.txt").write_text(transcript, encoding="utf-8")
    (job / "note.md").write_text(note, encoding="utf-8")
    (job / "status.json").write_text(
        json.dumps({"status": "transcript_ready", "expected_lang": "en", "duration_seconds": duration}),
        encoding="utf-8",
    )
    if selection is not None:
        (job / "selection.md").write_text(selection, encoding="utf-8")
    return job
