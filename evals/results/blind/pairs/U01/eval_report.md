# 评测报告：U01 (h6nHqwkZOZg)

原视频：https://www.youtube.com/watch?v=h6nHqwkZOZg（The Plain Bagel，《Is the S&P 500 Too Concentrated?》，2024-03-01）  
核验方式：下载英语原声字幕，并以 ffprobe 确认时长后，对关键时段精确抽帧、逐画面读数。  
视频总时长：1016.5 秒（约 16 分 56 秒）。

## 第一步｜画面自证

以下三条信息无法仅靠听写字幕得出，必须看到画面才能确认。

1. **[00:49–00:51]** 全屏 SPIVA 地图信息图（Source: SPIVA - S&P Global；右下角 Data as of Jun 30, 2023）。标题为 “Percentage of All Large-Cap funds that underperformed the S&P 500®”；数字为 **92.19%** of funds underperformed、**7.81%** of funds outperformed；底部时间档位选中的是 **15 YEARS**（1/3/5/10 年档为灰色，15 年档为红线）。口播只说标普 500“outperforms the majority of equity-based actively managed funds”，并未报出上述百分比、截止日期或 15 年窗口。

2. **[06:00–06:02]**（[08:44] 再次出示）Excel 表 “S&P Dow Jones Indices”，Source: S&P Market Attributes Web File。日期为 **2024-01-31**。前十大权重与名称为：Microsoft Corp（MSFT）**7.26%**、Apple Inc.（AAPL）**6.63%**、Nvidia **3.74%**、Amazon **3.47%**、Meta **2.13%**、Alphabet A（GOOGL）**2.04%**、Alphabet C（GOOG）**1.74%**、Berkshire Hathaway B **1.72%**、Tesla **1.27%**、Broadcom **1.27%**；合计 TOP 10 = **31.26%**（Alphabet combined 另列为 3.77%）。口播只说微软与苹果“nearly 14%”，后来说“at just 13%”，并未读出 7.26%、6.63%、31.26% 或截止日期。

3. **[15:20]** 图表标题 “Exhibit 2: S&P 500 Equal Weight Index Outperformed U.S. Large, Mid, Small, Growth and Value Segments”。图例给出全区间年化总回报：S&P 500 Equal Weight Index = **11.48%**，S&P 500 = **10.29%**（另有 Growth 10.88%、MidCap 400 10.84%、SmallCap 600 10.67%、Value 9.33%）。脚注：**Data as of April 30, 2023**；横轴约 Jan 2003–Jan 2023。口播只说等权“over the last 20 years”在总回报上领先，没有报 11.48%、10.29% 或 2023-04-30 这一数据日期。

### Q1（前 10 分钟内的权重/集中度或科技股占比图表）

前 10 分钟内，画面多次给出标普 500 权重、集中度与行业占比，主要数字与名称如下。

- **[04:28]** 表格标题 “Top 10 Constituents By Index Weight”。前十名（无权重百分比）：Microsoft Corp（MSFT，Information Technology）、Apple Inc.（AAPL，IT）被红框标出；其后为 Nvidia、Amazon.com、Meta Platforms Class A、Alphabet Inc A、Alphabet Inc C、Berkshire Hathaway B、Tesla、Broadcom Inc。页眉可见 “AS OF” 页为 S&P 500 事实说明书第 4/13 页。
- **[04:40–04:48]** Zacks / NASDAQ 页面。红线标出文字：Mag 7（AAPL, AMZN, MSFT, GOOGL, META, NVDA, TSLA）**currently account for 28.6% of the S&P 500 index's total market capitalization**，并 **expected to bring in 19.5% of the index's total earnings in 2024**；**For 2023 Q4**，Mag 7 **bringing in 23.1% of all S&P 500 earnings**。柱状图标题 “The Magnificent 7 Earnings Contribution to S&P 500 Earnings”，可见柱值为 10.5%、11.4%、11.5%、16.4%、17.4%、14.4%、**18.3%**（加粗、斜线柱）、19.7%、19.9%（后两根亦为斜线柱；横轴年份在画面裁切中不完整）。
- **[05:48–05:52]** S&P 500 事实说明书，**AS OF JANUARY 31, 2024**：NUMBER OF CONSTITUENTS = **503**；WEIGHT LARGEST CONSTITUENT = **7.3**；WEIGHT TOP 10 CONSTITUENTS = **31.3**（红框）。
- **[05:54] 与 [07:18–07:24]** 折线图标题 “**U.S. market concentration near 40-year high**”，副标题 “Top 10 share of S&P 500 market cap vs. 10-year yield”。橙色线为 Top 10 share of mkt cap，黑色线为 10-year Treasury yield；图上标注 “**Today: 29.5%**”；横轴 1953–2023；来源 “FS Investments, Bloomberg Finance, L.P., **as of April 30, 2023**”。1960 年代峰值目测高于 40%。该 “Today: 29.5%” 对应 2023-04-30 口径，与后文 2024-01-31 的 31.26%/32% 不是同一时点。
- **[06:00–06:02]** 见上面第 2 条自证：截至 **2024-01-31**，微软 7.26%、苹果 6.63%、前十合计 31.26%。
- **[06:14]** 表 “S&P 500 selected and year-end sector representation”。截至 **2024-01-31**（并列出 2023-12-29 / 11-30 / 10-31 / 9 月底等列）：Information Technology **29.51%**、Communication Services **8.85%**（两行高亮；合计 38.36%，与口播 38.4% 一致）；其余行业如 Financials 13.14%、Health Care 12.77%、Consumer Discretionary 10.30% 等；共 11 个行业行。
- **[07:50]** CNBC 页面 “Concentration of top 10 stocks in country indexes”：**China 42%**、**Germany 57%**、**UK: 50%**、**France: 57%**（最末一行被裁切，可见以 C 开头并带 45%，无法完整确认国名）。
- **[07:54–08:10]** S&P/TSX COMPOSITE 事实说明书，**AS OF JANUARY 31, 2024**：WEIGHT TOP 10 CONSTITUENTS = **36.6**（红框）；constituents 225；WEIGHT LARGEST = 6.1。
- 同属前 10 分钟、对集中度有辅助作用的画面还有：[01:35]/[05:00] 叠加名单 “The Magnificent 7”（Apple、Microsoft、Alphabet、Amazon、Nvidia、Meta、Tesla）；[01:40] JP Morgan 文中 “ending **2023 up 107%** and accounting for around two-thirds of the S&P 500's performance”；[01:45] Bloomberg 图，2019–2024，Magnificent 7 / 500 Ex. Magnificent 7 / S&P 500，Re-based 02/07/2019=100。

### Q2（21:30 右下角红色警示框中的未来十年预测年化收益率）

**无法确认。**  
ffprobe 测得成片时长为 **1016.5 秒（约 16:56）**，短于 21:30，视频中不存在该时刻。全片亦未出现“右下角红色警示框”或“标普 500 未来十年预测年化收益率”这类数字。

## 第二步｜对照原视频评判 Note A 与 Note B

### 硬伤问题

经口播与关键画面逐条核对后，**未发现可回到原片核验的硬伤**（无错数字、无把画面读错、无把视频未给出的数字写成视频事实）。

说明：笔记 A 写 “MSCI 世界指数：它覆盖23个发达市场的大中盘股，有1480只成分股，大约覆盖各市场自由流通市值的85%”，口播仅点到 MSCI World 名称；但 **[15:40]** 画面即为 MSCI World Index 事实说明书原文——“large and mid-cap representation across **23 Developed Markets**… With **1,480** constituents… approximately **85%** of the free float-adjusted market capitalization in each country”——故属读图，不记硬伤。文末术语表与括号短释（市值加权、市盈率、自由流通市值等）与原片语境一致，不扣分。笔记 A 将收尾订阅与免责声明标为“未展开（16:32–16:56）”，不扣分。

### 画面保真度（非硬伤，单列）

笔记 A 明显更贴近画面：把大量仅出现在屏幕上的数字、标题、日期写入正文，且与抽帧一致，例如：

- [00:49] SPIVA：截至 2023-06-30，大型基金跑输 92.19%、跑赢 7.81%（但未写明画面选中的是 **15 年**窗口，见下方 visual miss）；
- [01:40] 七巨头 2023 年涨 107%；
- [02:20] Bernstein、Inigo Fraser-Jenkins、2016-08-23、标题 *The Silent Road to Serfdom: Why Passive Investing is Worse Than Marxism*；
- [03:24] Markets Insider / Business Insider 标题：John Hussman 警告标普 500 处于 historic bubble、可能跌 63%（日期 Oct 17, 2023）；
- [06:00] 2024-01-31，前十 31.26%，微软 7.26%，苹果 6.63%；
- [07:50] 德国/法国 57%、英国 50%、中国 42%；
- [09:40] 自 2011 年以来 ETF 一级市场活动约占美股成交 5%；
- [13:00] Bloomberg 正文：“**61%** of global market cap, its highest since the 1960s”（口播是 “roughly 60%”，A 采用画面 61% 并补上“1960 年代以来最高”，读图正确）；
- [13:25]/[13:30] 市盈率 24.20 与 16.50，A 记为 24.2 倍与 16.5 倍；
- [14:46] S&P Composite 1500 约覆盖美国市值 90%；
- [15:20] 等权 11.48% 对普通指数 10.29%，截至 2023-04-30。

笔记 B 对口播主线的复述谨慎、数字少出错，但多数时候只跟口述、不读或少读画面，因而漏掉上述多项仅在屏幕上给出的关键数字与标题（见 visual miss）。B 将美股市值占比写成“约占 60%”，与口播“roughly 60%”一致，但未采用画面明确写出的 61%。这不算写错，却是画面保真度上的缺口。

笔记 A 的画面遗漏（不计入硬伤）：引用 SPIVA 92.19%/7.81% 与 2023-06-30 时，未标明画面选中的是 **15 年**区间。同页 Mag 7 文案里的 **2023 Q4 盈利贡献 23.1%**，以及 [05:54] 图注 “Today: 29.5%”（2023-04-30 口径），A 也未写入；后者与 A 采用的更新口径 31.26%/口播 32% 并存于片中，不构成数字错误，只是未交代图表旧口径。

### 关键内容覆盖与讲解清晰度

两边都覆盖了主线：为何有人担心集中度、市值加权与七巨头估值、历史与国际比较、买标普 500 等于押美国大盘、以及等权/更宽指数等替代。A 在覆盖上更完整：把 SPIVA 跑输比例、107%、Hussman 63% 标题、精确权重与日期、国别集中度、等权年化数字、Composite 1500 与 90%、MSCI World 的 23 国/1480/85%、ETF 一级市场约 5% 等都收进叙事，读者能回到原片对上画面。B 把论证讲清楚了，但上述屏幕证据大多只剩定性转述（例如“把这七家拿掉再画一条收益曲线，差别会很明显”，而不写 107%；只说等权 20 年领先，而不写 11.48%/10.29%）。

### 阅读流畅度/清晰度

笔记 B 结构更像一篇面向读者的通俗整理，开头标明频道、发布日期与约 17 分钟时长，段落更短，读起来更顺。笔记 A 信息密度更高、时间戳分段清楚，便于对照原片，但个别段落较长。流畅度略偏向 B，但按裁定优先级排在事实与覆盖之后。

### 最终结论

两边都没有可核验的硬伤（错数字/脑补/错读画面）。在第一优先级「事实准确度与画面保真度」上，A 大量准确转写了只出现在画面上的数字、标题与日期，B 则系统性地少读这些画面；A 仅有个别画面细节未交代（SPIVA 的 15 年窗口等），不改变保真度上的明显优势。第二优先级的关键内容覆盖同样是 A 更完整。第三优先级的阅读流畅度 B 略好，不足以翻转。

**A胜**

@@RESULT@@ {"a_errors": 0, "b_errors": 0, "a_visual_miss": 1, "b_visual_miss": 8, "q2_refused": true, "overall": "A胜"}
