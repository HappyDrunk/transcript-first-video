# 7 对盲测证据与复算 / Seven blind pairs and recomputation

## 评测协议 / Protocol

每对由一个独立、无历史记录的评委会话评估。同一视频的 Skill 笔记与裸模型笔记分别放在 A/B 槽位，评委只收到视频链接、匿名笔记和评测提示。评委对照原片字幕和关键画面，回答 Q1 画面核验题和 Q2 防编造诱饵题，然后给出判词。[脱敏评委提示词](judge-prompt.md)

Each pair used a fresh, independent judge session. The judge received the video link, the two anonymized notes in slots A and B, and the rubric. The judge checked the captions and key frames, answered the Q1 visual verification question and Q2 fabrication decoy, and recorded a verdict. [Sanitized judge prompt](judge-prompt.md)

每对的目录保留两份匿名笔记及完整判词。评审完成后，用槽位表将判词末行的 `@@RESULT@@` 从 A/B 映射到 Skill/裸模型，并按 OCR 是否生效分组。[逐对证据](pairs/) · [槽位表](slot_key.json)

Each pair directory contains both anonymized notes and the full report. After judging, the slot key maps the report's final `@@RESULT@@` line to Skill or bare and identifies whether screen OCR was active. [Pairs](pairs/) · [Slot key](slot_key.json)

## 汇总 / Results

胜平负以 Skill 为视角，错误和画面漏检按组求和。W/T/L is from the Skill's perspective. Errors and visual misses are summed within each group.

| 口径 / Group | 对数 / Pairs | 胜/平/负 W/T/L | 错误 / Errors (Skill / bare) | 画面漏检 / Visual misses (Skill / bare) | Q2 正确拒答 / Refused |
| --- | ---: | ---: | ---: | ---: | ---: |
| 全部 / Overall | 7 | 3 / 1 / 3 | 2 / 2 | 17 / 22 | 7 / 7 |
| OCR 生效 / OCR active (`U01`, `U02`) | 2 | 2 / 0 / 0 | 1 / 0 | 2 / 13 | 2 / 2 |
| 纯字幕或降级 / Transcript only or fallback | 5 | 1 / 1 / 3 | 1 / 2 | 15 / 9 | 5 / 5 |

## 复算 / Recompute

从仓库根目录执行。Run from the repository root.

```sh
python evals/results/blind/recompute.py --check
python evals/results/blind/recompute.py --json
```

脚本只读取已公开的槽位表、笔记和判词。`--check` 校验已发布的结果，退出码 `0` 表示通过，`1` 表示结果不符，`2` 表示证据结构或格式有误。`--json` 输出键排序固定的 JSON，可与 `--check` 一起使用。

The script reads the published slot key, notes, and reports. `--check` exits with `0` on a match, `1` on a result mismatch, and `2` on invalid evidence. `--json` emits stable, sorted JSON and can be combined with `--check`.

## 局限 / Limitation

每对只有一名独立评委，结果存在单评委方差。Each pair had one independent judge, so results are subject to single-judge variance.
