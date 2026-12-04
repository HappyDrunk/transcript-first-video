# CHESS: A Framework for Evaluation of Self-Adaptive Systems based on Chaos Engineering | Presentation

## 先记住一句话

自适应性系统常常缺少一套能在系统真正跑起来以后做系统化评估的方法。CHESS 用混沌工程主动注入故障，再靠自监控和系统管理服务，看系统能不能从异常里恢复。

## 这场在谈什么、谁

Moeen Ali Naqvi 来自挪威奥斯陆的 Simula Research Laboratory，数据驱动软件工程部门，在 SEAMS 2023 介绍制品论文 CHESS：一套基于混沌工程、用来评估自适应性系统的框架。合著者还有 Sehrish Malik 和 Leon Moonen。适合关心自适应、自愈系统如何在运行时被系统化评估的研究人员和工程人员。

## 发布或主张了什么

这套制品提供预置的功能级和基础设施级故障注入场景，自监控服务会留下大量日志，系统管理服务则对异常作出反应并尝试恢复。它还用来比较不同类型的系统故障，以及演示应用可能出现的级联效应。讲者认为，它能为自适应系统的新方法提供系统化评估，组件可复用、可扩展、可修改，也可改用于新案例。复制包在 Zenodo，右侧还有完整视频的二维码。

## 主线讲了什么

### 现有评估为什么不够用 · 00:40–01:16

先要补上更系统的评估方法，而且要能看运行时表现。现有方法多半建立在系统设计阶段的模型上，到了运行层就不一定好用。

不少自适应、自愈系统（注：能自行调整或自行修复的系统）里还有机器学习、人工智能，或本身就是黑盒组件，评估会更困难。各系统的适应策略也不一样。更麻烦的是，系统运行起来以后还可能出现设计时没考虑到的涌现行为。

### 在 MAPE-K 回路上补上自监控和故障注入 · 01:34–01:36

讲者从大家熟悉的 MAPE-K（注：监控-分析-规划-执行循环） 反馈环说起：他们把传统的被管系统、管理系统，再配上系统自监控和故障注入组件，用来支撑评估。图里，自愈系统按故障检测、诊断、恢复来组织，分别对应监控、分析与规划、执行，知识放在中间；回路下方则是系统自监控，以及用于混沌实验的故障注入。

### 混沌实验怎么跑，又怎样嵌进评估流程 · 02:00–04:14

混沌工程（注：用受控故障检验系统韧性）实验通常有多步：先对系统的稳态提出假设，再引入混沌，检查系统是仍按预期表现，还是已经偏离正常行为，最后把混沌回滚。这套动作会迭代进行，同时持续监控系统偏离了多少。系统里的薄弱环节，可能出在人员、流程、实践、应用、平台或基础设施。

这套方法把上述做法嵌进完整评估流程。设计阶段先定义稳态、建立关于正常行为的假设，并据此设计混沌实验，形成一个实验池。运行时从池子里选出实验、向系统注入故障，同时检查稳态；监控工具会产生各类日志，再按用户需求或要考察的质量属性做评估，评估结果变成反馈，又可用来设计新的实验。流程里有的步骤属于设计时，有的属于运行时，可以反复转起来。

### 部署架构和两个演示应用 · 04:24–06:04

实现部署在 Kubernetes 环境里。集群中有多组服务，并用负载均衡器（MetalLB）和集群外通信；同时启用了 Istio 注入，监控工具包括 Prometheus、Grafana 和 Kiali。集群外还有用户界面服务、数据存储，以及用来查看日志和服务健康状况的监控界面。系统管理器扮演管理系统，有能力修复或从错误中恢复；故障注入模块负责注入故障，并和系统监控一起生成混沌日志。

他们用两个演示应用来检验这套方法。第一个是开源应用 Yelb：Istio 服务图里能看到 yelb-ui、redis-server、yelb-db 和 yelb-appserver。用户在界面上为不同条目投票，流量从应用服务器走到数据库。

第二个是他们自己做的 Smart office 案例，包含温度、运动、外部天气等服务，用来模拟办公环境。系统要满足一批需求，比如办公室温度，以及按用户要求控制的照明水平。服务图里还能看到加热控制、MQTT 代理、用户界面、灯光控制，以及加热和灯光执行器等组件。

### 制品怎么用，以及五类故障场景 · 06:16–08:16

制品以虚拟机形式提供。目录里有启动集群的文件、Smart office 应用、Yelb 应用，chaos 文件夹里是具体场景，另外还有 system manager 和 system monitor。跑 Smart office 或 Yelb 场景的步骤也写在虚拟机里的 README 中。

两边都先用 `python3 cluster.py` 启动集群。Smart office 接着运行 `python3 system_monitor.py X Y`，激活 `~/.venvs/chaosEnv/bin/activate`，再执行 `chaos run scenario-X.yaml`。Yelb 则是 `python3 system_monitor.py X 0`，用 `./numpods.sh` 记录 pod 情况，再用 `python3 fastvote.py <url>` 给 yelb-app 加负载。两种场景都可以选做 `istioctl dashboard kiali` 和 `istioctl dashboard grafana`。

故障注入共准备了五类场景，选择理由在论文里讨论过，主要针对微服务系统里较常见的故障。例如：已部署的传感器突然掉线，或送出错误读数；正在运行的服务请求率过高。每个场景在制品里都有对应文件。

五类场景的完整定义如下。

- FS-1：a deployed sensor is down unexpectedly，已部署的传感器意外停机
- FS-2：a deployed sensor sends erroneous readings，已部署的传感器送出错误读数
- FS-3：a running service is down abruptly，正在运行的服务突然停机
- FS-4：a running service is delayed，正在运行的服务出现延迟
- FS-5：a running service is loaded with a high service request rate (SRR)，正在运行的服务被加上很高的服务请求率

映射表把这全部五个场景对应到故障层级和目标应用：Sensor Down 与 Sensor Faulty 的层级是 Infrastructure and Functional，目标是 Smart-Office。Service Delayed 与 Service Down 的层级是 Infrastructure，目标也是 Smart-Office。High SRR 的层级是 Infrastructure，目标是 Yelb-App。

| 故障注入 | 故障层级 | 目标应用 |
| --- | --- | --- |
| Sensor Down | Infrastructure and Functional | Smart-Office |
| Sensor Faulty | Infrastructure and Functional | Smart-Office |
| Service Delayed | Infrastructure | Smart-Office |
| Service Down | Infrastructure | Smart-Office |
| High SRR | Infrastructure | Yelb-App |

右侧还有一份 Chaos Experiment Template，别人若要跑自己的实验，可以用它来写。模板里先写 steady-state-hypothesis，探测类型为 probe，由 python 模块 `chaosk8s.probes` 提供，函数可选用 `deployment_available_and_healthy`、`battery_charged`、`timely_response` 等，参数包括 `service_name` 和 `namespace`，容差为 true。混沌方法是 chaos-method，函数可选用 `inject_fault`、`deprecate_battery`、`inject_delay`、`terminate_pods`、`load_service`，并设置前后暂停秒数。

### 现场演示：有自愈时能恢复，关掉管理服务后会级联失败 · 08:19–11:00

演示按 README 做场景一：打开新终端，先创建集群。一般要两三分钟，这次为了节省时间做了快进，随后集群部署成功。接着启动系统监控和系统管理服务，可以看到 system manager 在运行，作为自愈系统；一旦发生故障注入，它可能介入并把系统从故障中恢复。

再开一个终端跑混沌脚本，进入目录后选择场景一。等这些服务都就绪，就执行这次混沌实验。终端里出现的是损坏传感器数据的实验；系统检测到故障，并完成了恢复。

然后他们关掉 system manager，此时已经没有自愈服务在跑，再执行同一套故障注入。系统会出现一些警告，但没有 system manager，无法从故障中恢复：一种错误引出另一种，最后进入级联失败（注：一个故障牵出一串后续故障）。终端也写着服务无法恢复，并导致级联失败。

## 今天立刻动手一步

若你要评估自己的自适应方案，先按虚拟机里的步骤把集群和 system_monitor、system_manager 拉起来，执行 `chaos run scenario-X.yaml`，再关掉 system_manager 后重跑同一脚本，对照系统还能不能恢复。（改写讲者做法）

## 术语速查

- **自适应性系统 / 自愈系统（self-adaptive systems / self-healing systems）**：运行中根据环境或自身状态改行为的叫自适应；出故障后尝试恢复的叫自愈，常合称为 SAS/SHS。
- **MAPE-K**：一种把监控、分析、规划、执行和共享知识连在一起的自适应控制回路。
- **故障注入（fault injection）**：按预先设计把错误、中断或压力引入正在运行的系统，以便观察它的反应。
- **混沌工程（chaos engineering）**：在清楚系统正常状态之后，主动制造扰动，验证它在压力下还能否保持或恢复预期行为。
- **稳态（steady state）**：做混沌实验前先约定的“正常样子”，用来判断注入故障后系统有没有偏离。
- **级联失败（cascading failure）**：系统里一处出错后，压力或错误传到其他部分，使故障范围扩大，更难恢复。

---

未展开内容：大纲预告（00:16–00:38）
