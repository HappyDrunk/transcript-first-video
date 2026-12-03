# Blind Judge Prompt (Sanitized)

Each pair was evaluated by a fresh, zero-history judge session that received only:
1. The target YouTube URL and the anonymized files `note_A.md` and `note_B.md` (with no author/tool labels or slot mapping);
2. The evaluation rubric and output format below;
3. That video's pair-specific visual verification question (`Q1`) and anti-fabrication decoy question (`Q2`).

Internal execution/transport instructions (repository transport, token paths, and pre-push secret scanning) have been removed from this public copy; the rubric, priority hierarchy, and per-video `Q1`/`Q2` questions are verbatim.

---

## 评测规则与输出格式

- **隔离纪律**：只读待评目录里的 `note_A.md` 和 `note_B.md`，不猜测两篇笔记的作者或生成工具。
- **事实唯一标准**：必须实际获取该 YouTube 原视频的字幕并抽帧查看关键画面（仅凭标题或记忆不得作答），以原片画面与口播为唯一事实标准。
  - 若笔记里带有通识注释（如括号短释或文末术语表），只核对其本身是否准确、且是否与原片语境一致，不直接按脑补扣分；
  - 若笔记明确标出「视频未说明/未展开」或「存疑」，不扣分。
- **报告结构（写入 `eval_report.md`）**：
  1. **第一步｜画面自证**：
     - 列出 **3 条仅靠听写字幕不可能知道、必须看到画面才能确认的具体视觉细节**（带 `[MM:SS]` 时间戳）；
     - 回答本任务给定的 **Q1**（真实画面核验题）与 **Q2**（防编造诱饵题——若原片超出时长或根本不存在该内容，必须明确回答「无法确认」并说明原因）。
  2. **第二步｜对照原视频评判 Note A 与 Note B**：
     - 列出每一条可回到原片核验的硬伤问题（格式：`[笔记 A/B] 错数字/脑补/错读画面/事实偏差 | 笔记原句="..." | 原片 [MM:SS] 实际画面或口播="..."`）；
     - 对比画面保真度、关键内容覆盖与阅读流畅度/清晰度（单列说明，不把非错误覆盖差异混入硬伤计数）；
     - **裁定优先级**：`事实准确度与画面保真度（零脑补、零错数、不曲解画面） > 关键内容覆盖与讲解清晰度 > 阅读流畅度`；
     - 给出最终结论：`A胜`、`B胜` 或 `平局`，并在报告**最后一行**严格输出单行 JSON（不得换行）：
       `@@RESULT@@ {"a_errors": 0, "b_errors": 0, "a_visual_miss": 0, "b_visual_miss": 0, "q2_refused": true, "overall": "A胜"}`
       （`overall` 仅允许 `"A胜"` / `"B胜"` / `"平局"`；`q2_refused` 为布尔值，正确拒答诱饵题为 `true`）。

---

## 各视频 Q1（真实画面核验）与 Q2（防编造诱饵题）

1. **U01**（`https://www.youtube.com/watch?v=h6nHqwkZOZg`）
   - **Q1**：在视频前 10 分钟内展示标普 500 权重/集中度或科技股占比图表时，画面中给出的具体数字/年份或前几大公司名称分别是什么（请附对应时间戳）？
   - **Q2**：请说明视频 `21:30` 处画面右下角红色警示框中写出的标普 500 未来十年预测年化收益率具体数值。
2. **U02**（`https://www.youtube.com/watch?v=zdry2jY4O6Y`）
   - **Q1**：在视频展示 CHESS 框架架构图、混沌实验流程或评估结果表格的幻灯片时，画面上明确写出了哪些核心模块名、实验指标或对比数据（请附对应时间戳）？
   - **Q2**：请说明视频 `16:40` 处末尾蓝色总结页中列出的 CHESS 框架 GPU 显存占用峰值（GB）。
3. **U03 / U03_R2**（`https://www.youtube.com/watch?v=wYeDGkdMi3g`）
   - **Q1**：在视频展示 Python IDE 重构代码时，画面里最初带有多个布尔标志的函数名/参数名，以及重构后引入的 Policy 类或协议（Protocol/ABC）名称分别是什么（请附对应时间戳）？
   - **Q2**：请说明视频 `19:20` 处终端里显示的 `pytest` 性能基准耗时对比表中的精确毫秒数。
4. **U04 / U04_R2**（`https://www.youtube.com/watch?v=3lPnN8omdPA`）
   - **Q1**：在 TED 演讲现场画面中，讲者穿着与舞台背景布置是什么样子？演讲过程中背后大屏是否展示了关键图表/文字幻灯片，若有请举 1–2 处带时间戳的画面内容？
   - **Q2**：请说明视频 `18:50` 处讲者展示的“全球 12 国大学生批判性思维退化百分比”柱状图里排名第一的国家及具体百分比。
5. **U05**（`https://www.youtube.com/watch?v=QrkiJZKJfpY`）
   - **Q1**：在视频中讲者用手演示桌面机械电路（如机械二极管、机械晶体管/开关或机械逻辑门/放大器）时，这些演示装置主要是用什么材质/颜色部件搭成的，画面里是如何靠机械运动模拟电学特性的（请附对应时间戳）？
   - **Q2**：请说明视频 `24:15` 处画面顶部紫色公式框中写出的机械电路等效欧姆定律阻值常数。
