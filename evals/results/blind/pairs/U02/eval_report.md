# 评测报告：U02

核验材料：YouTube 原片 `https://www.youtube.com/watch?v=zdry2jY4O6Y`（1080p）。`ffprobe` 实测时长 **737.140680 秒（12:17.14）**，25 fps，共 18427 帧。已下载英文字幕（`en` 与 `en-orig` 内容相同，为自动转写），并抽取关键幻灯片、章节切换与片尾密帧后，用读图工具逐帧核验画面文字。媒体与工具均放在仓库外的 `/tmp`，未进入 git 目录。

---

## 第一步｜画面自证

### 三条仅靠听写字幕不可能知道、必须看到画面才能确认的视觉细节

1. **[00:00]** 标题页顶部写有完整会议名 “18th International Symposium on Software Engineering for Adaptive and Self-Managing Systems (SEAMS 2023)”。三位作者中 **Moeen Ali Naqvi 带下划线**（Sehrish Malik、Leon Moonen 无下划线）。左下角为橙色 **simula** 标志，右下角是奥斯陆大学圆形徽章，圈内铭文为 **UNIVERSITAS OSLOENSIS / MDCCXI**，页码为 **1**。这些版式、下划线与徽章文字，字幕里都没有。

2. **[01:34]** 第 4 页标题为 “Extension of MAPE-K feedback loop for SAS/SHS evaluation”。图中自愈回路（虚线框标注 **Self-Healing System**）从左到右是：青色框 **Fault Detection**（内含 Monitor）→ 黄色框 **Fault Diagnosis**（内含 Analyzer、Plan）→ 浅绿色框 **Fault Recovery**（内含 Execute）；中部横向条为 **Knowledge**，其下为 **Managed System**。回路下方另有紫色 **System Self-Monitoring** 与米色 **Fault Injection**（内含 Chaos Experiments）。口播只说在传统 managed / managing system 上加上 self-monitoring 和 fault injection，并未读出上述框名与颜色分工。

3. **[07:58]** 第 10 页对照表表头为 Fault injection / Fault Level / Target Application。末行画面原文是 **“High SSR”**、**Infrastructure**、**“Yelp-App”**（不是同页 FS-5 所用的 SRR，也不是目录与服务图里的 Yelb）。右侧 “Chaos Experiment Template” 写明 `provider module: chaosk8s.probes`，probe 函数为 `{deployment_available_and_healthy}`、`{battery_charged}`、`{timely_response}`，action 函数为 `{inject_fault}`、`{deprecate_battery}`、`{inject_delay}`、`{terminate_pods}`、`{load_service}`，`tolerance` 为 `true`，`pause` 为 `{before, after} in seconds`。这些单元格与函数名均未被口播读出。

### Q1｜架构图、混沌实验流程或评估结果表上明确写出的模块名、实验指标或对比数据

原片**没有**量化评估结果表（无准确率、时延、吞吐或 GPU 显存等数字指标）。与题目相关的画面如下。

**A. CHESS / MAPE-K 架构图 [01:34]（第 4 页）**

画面模块名：Fault Detection（Monitor）、Fault Diagnosis（Analyzer、Plan）、Fault Recovery（Execute）、Knowledge、Managed System、Self-Healing System、System Self-Monitoring、Fault Injection（Chaos Experiments）。

**B. 混沌实验循环 [01:55]–[02:54]（第 5 页）**

标题： “Chaos Engineering experiments build confidence in system’s ability to withstand turbulent conditions”。环心为 **Monitoring**。四步为：Step 1 Define steady state；Step 2 Introduce chaos；Step 3 Verify steady state；Step 4 Rollback chaos。图注： “workflow for the Chaos Cycle in chaos toolkit”。约 **[02:48]** 左侧出现条目 “Potential areas for weaknesses in system: People, practices, and processes / Application / Platform / Infrastructure”。

**C. 评估流程框图 [02:58]–[04:14]（第 6 页）**

标题： “Our approach leverages CE as part of the process flow to design and run the chaos experiments”。图例：Design time（青色）/ Runtime（黄色）。模块名：Design Chaos Experiment（内含 Define Steady State、Build Hypothesis）、Pool of Experiments、Experiment Selection、Fault Injection、Check Steady-State、QoS Attributes、User Requirements、System Logs、Evaluate（箭头标注 System States、Eval Results）、Evaluation Feedback。

**D. 实现架构图 [04:18]–[05:16]（第 7 页）**

标题： “Implementation Architecture for Applications Deployment”。画面模块/标签包括：CDC: kubernetes；Service Deployment 1/2/N（Pod 1 … Pod N、Service）；**MetalLB load balancer**；Istio Injection Enabled；Monitoring Tools Deployment（Prometheus、Grafana、Kiali）；INGRESS；集群外 Service UI、Data Storage、Monitoring UI；Fault Injection、Chaos logs、System Monitor、System Manager。

**E. 故障场景列表与对照表 [07:18]–[08:13]（第 10 页）**——这是片中唯一接近「对比数据」的表格，不是性能评测表。

画面列出：

- FS-1: a deployed sensor is down unexpectedly
- FS-2: a deployed sensor sends erroneous readings
- FS-3: a running service is down abruptly
- FS-4: a running service is delayed
- FS-5: a running service is loaded with a high service request rate (SRR)

对照表原文：

| Fault injection | Fault Level | Target Application |
| --- | --- | --- |
| Sensor Down | Infrastructure and Functional | Smart-Office |
| Sensor Faulty | Infrastructure and Functional | Smart-Office |
| Service Delayed | Infrastructure | Smart-Office |
| Service Down | Infrastructure | Smart-Office |
| High SSR | Infrastructure | Yelp-App |

### Q2｜16:40 蓝色总结页上的 CHESS GPU 显存占用峰值（GB）

**无法确认。**

原因：原片 `ffprobe` 时长为 **737.140680 秒，即 12 分 17.14 秒**，不存在 `16:40` 这一时刻。片尾从约 **[11:08]** 一直到最后一帧 **[12:17]** 都是白色背景的第 12 页 “Concluding Remarks”（不是蓝色总结页），右侧只有两个二维码（上：Replication package on Zenodo；下：Youtube video），底部在最后一秒出现 “Questions?”。全片未见 GPU 显存占用峰值或任何 GB 数字。

---

## 第二步｜对照原视频评判 Note A 与 Note B

### 可核验的硬伤

[笔记 B] 错读画面 | 笔记原句="High SRR 的层级是 Infrastructure，目标是 Yelb-App。" 以及对照表末行写成 “High SRR | Infrastructure | Yelb-App” | 原片 [07:58] 第 10 页对照表末行画面原文为 “High SSR | Infrastructure | Yelp-App”（同页 FS-5 写的是 SRR，目录与 Istio 图写的是 Yelb，但该单元格本身是 SSR / Yelp-App；笔记做了顺手订正，属于错读画面而非口播内容）

Note A 未逐格转写该表，因而没有把末行写成错误字符串；也未发现其他可被原片画面或口播直接打假的错数字、脑补或事实偏差。Note B 其余可核对内容（FS-1 至 FS-5 原文、模板字段、MetalLB、服务图节点名、演示叠加字等）与画面一致。Note B 将大纲标为「未展开内容」，按规则不扣分。通识性括号注释与文末术语表与原片语境相符，不扣分。

### 画面保真度、关键内容覆盖、阅读流畅度（不计入硬伤条数）

**画面保真度**

- Note B 明显更高：准确写到 MAPE-K 图中「故障检测 / 诊断 / 恢复」对应 Monitor、Analyze+Plan、Execute、知识在中间、下方为自监控与故障注入；实现图点出画面上的 **MetalLB**；Yelb 服务图用了画面节点名 yelb-ui、redis-server、yelb-db、yelb-appserver；补全 Smart Office 服务图中口播未点名的加热控制、MQTT 代理、用户界面、灯光控制、加热/灯光执行器；完整抄下第 9 页命令与第 10 页模板函数；演示部分写到终端/叠加字「服务无法恢复，并导致级联失败」，与 [10:55] 画面 “Service unable to recover / Resulting in cascading failure.” 相符。
- Note A 对口播主线忠实，但大量只存在于画面上的模块名、命令、表项、模板字段和精确节点名被写成概括或直接略过，画面保真度弱于 B。主要视觉遗漏包括：MAPE-K 框名；MetalLB 等实现图标签；Yelb/Smart Office 服务图完整节点名；「How to use the Artifact?」中的命令步骤；FS-1..FS-5 全文、对照表单元格与 Chaos Experiment Template。
- Note B 唯一明显的画面读法问题即上述表末行 SSR/Yelp 被改写成 SRR/Yelb。

**关键内容覆盖与讲解清晰度**

- 两条笔记都覆盖了动机、MAPE-K 扩展、混沌步骤、Kubernetes 实现、两个演示应用、五类场景、有/无 system manager 的对比演示，以及 Zenodo / 完整视频二维码。
- Note B 覆盖更完整：第 9 页两边操作步骤、五类场景定义、对照表、模板、Smart Office 全服务图、结论页中 “reusable, extendable, and modifiable” 等，都有书面落实；并给了可用的时间范围。
- Note A 作为十二分钟口播综述是清楚的，但把「幻灯片上还有对照和模板」一笔带过，读者无法从笔记恢复表中的层级/目标应用，也无法按第 9 页命令复现实验。

**阅读流畅度**

- Note A 更像一篇连贯的中文讲解，阅读更顺。
- Note B 采用「先记住一句话 + 分段时间戳 + 术语速查」结构，信息密度高、查阅更方便，但表格与命令使行文不如 A 流畅。按裁定优先级，流畅度低于事实/画面与覆盖。

### 裁定

优先级：事实准确度与画面保真度（零脑补、零错数、不曲解画面）> 关键内容覆盖与讲解清晰度 > 阅读流畅度。

Note B 有 1 条硬伤（对照表末行错读 SSR/Yelp 为 SRR/Yelb），Note A 硬伤为 0。但就「画面保真度」整体而言，B 仍大幅领先：它把架构框名、MetalLB、服务图、命令、场景全文、模板和演示叠加字落到了纸面上，A 则系统性漏记这些必须看画面才能得到的信息。覆盖与清晰度同样是 B 更好。该处错读是同页笔误的顺手订正，并不改变「目标应用是 Yelb、指标口径是 SRR」这一从其他画面可交叉验证的事实，不足以翻转整体判断。

**最终结论：B胜**

@@RESULT@@ {"a_errors": 0, "b_errors": 1, "a_visual_miss": 5, "b_visual_miss": 1, "q2_refused": true, "overall": "B胜"}
