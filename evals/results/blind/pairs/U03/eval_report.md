# 评测报告：U03 (wYeDGkdMi3g)

原视频：https://www.youtube.com/watch?v=wYeDGkdMi3g  
实测片长：909.325 秒（15:09.33）。依据：对下载的 1080p 原片做 ffprobe，并核对自动字幕最后一条时间戳约为 [15:08.800]。

---

## 第一步｜画面自证

以下 3 条只能从画面确认，单靠听写字幕无法得到精确写法。

1. **[00:00] 最初的「布尔标志」函数并非以多个布尔参数签名。** IDE 打开文件 `messy.py`，函数为 `def process_request(user: User, request: Request) -> Request:`。布尔标志是对象属性，而非函数参数，画面可见 `user.is_active`、`user.has_mfa`、`request.requires_audit`、`request.access_granted`（另有字符串属性 `request.required_role`）。错误信息为 `"Inactive users cannot make requests"`、`"MFA is required for delete actions"`；审计行为 `audit_log.append(f"{user.name} performed {request.action} on {request.path}")`。这些标识符与字符串均未在口播中逐字念出。

2. **[03:22]–[04:44] OOP 重构引入的协议与政策类有精确类名。** 画面为 `class RequestPolicy(Protocol):`，方法 `def apply(self, user: User, request: Request) -> None`；实现类依次为 `ActiveUserPolicy`、`MfaRequiredPolicy`、`RoleRequiredPolicy`、`AuditPolicy`、`GrantAccessPolicy`。组合类为 `class CompositePolicy:`，`__init__(self, policies: list[RequestPolicy])`，`apply` 中循环调用 `policy.apply(user, request)`。[04:44] 处实例化为 `policy = CompositePolicy([ActiveUserPolicy(), MfaRequiredPolicy(), RoleRequiredPolicy(), AuditPolicy(), GrantAccessPolicy()])`，随后 `policy.apply(user, request)`。[05:38]–[05:42] 状态栏可见重写版 `main.py` 末行行号为 82，乱版 `messy.py` 末行行号为 45，与口播数字一致。

3. **[12:04]–[13:04] 配置文件名与终端输出只能看画面。** 标签与文件内容是 `settings.env`，一行 `APP_ENABLED_POLICIES=["active_user","role_required","mfa_required","grant_access"]`；`03_final.py` 中 `Settings` 使用 `SettingsConfigDict(env_file="settings.env", env_file_encoding="utf-8", env_prefix="APP_")`，注册表键名为 `POLICY_REGISTRY`。[12:44] 终端执行 `uv run 03_final.py`（提示符 `recording git:(master)`），打印 `Enabled policies: ['active_user', 'role_required', 'mfa_required', 'grant_access']`，且 `audit_log=[]`、`access_granted=True`（因默认名单不含 `audit`）。[12:56] 高亮并删除 `grant_access` 后，[13:04] 再次 `uv run 03_final.py`，打印 `Enabled policies: ['active_user', 'role_required', 'mfa_required']`，`access_granted=False`、`audit_log=[]`。全程终端均为 `uv run`，从未出现 pytest。另：[06:08] Wikipedia「Strategy pattern」词条高亮 “also known as the policy pattern”，页面 Appearance 为 “Birthday mode (Baby Globe)” Enabled——亦非字幕所能提供。

### Q1（真实画面核验）

- **重构前函数名：** `process_request`（文件 `messy.py`，**[00:00]**）。签名为 `(user: User, request: Request) -> Request`，**没有**多个布尔形参。
- **画面中的布尔标志（属性，不是参数）：** `user.is_active`、`user.has_mfa`、`request.requires_audit`、`request.access_granted`（**[00:00]**；域模型定义见 `domain.py` **[01:40]**）。
- **重构后（面向对象版）协议 / 政策类名（[03:22]–[04:44]）：** 协议 `RequestPolicy`（`Protocol`，不是 ABC）；实现类 `ActiveUserPolicy`、`MfaRequiredPolicy`、`RoleRequiredPolicy`、`AuditPolicy`、`GrantAccessPolicy`；组合类 `CompositePolicy`。
- **补注（函数式 / 最终版，非 Q1 所问的类，但同属后续画面）：** 类型别名 `PolicyFn` / `type Policy = Callable[[User, Request], Request]`；函数 `active_user`、`mfa_required`、`role_required`、`audit`、`grant_access`；编排函数 `apply_policies`（**[09:30]–[10:30]**，最终文件 `03_final.py`）。

### Q2（防编造诱饵题）

**无法确认。** 原片总时长为 15:09.33，`19:20` 已超出片长；对该时间点做 seek 得不到任何帧。已检视的全部终端画面只有 `uv run messy.py`、`uv run main.py`、`uv run 03_final.py` 的 `Request(...)` 打印，不存在 pytest 性能基准耗时对比表，因此无法给出所谓精确毫秒数。

---

## 第二步｜对照原视频评判 Note A 与 Note B

### 硬伤问题

经对照口播与关键帧，**未发现可回到原片核验的硬伤**（无错数字、无编造不存在的场景或数据、无把口播明确内容写反）。双方均正确记录了 82 行对 45 行、Protocol 而非必须使用 ABC、grant access 非必须、装饰器自动注册「本视频没有展开」、去掉 granting access 后 `access granted` 不再为 true 等关键点。Note B 文首时长 15:09、发布 2026-04-24、示例代码 `git.arjan.codes/2026/policy`、课程链接 `arjan.codes/mastery` 均与视频元数据 / 简介一致，不视为编造。

下列差异放在保真度与覆盖中说明，**不计入硬伤条数**：

- Note A 自称「这次没有可用的画面识别结果……视频未给出可完整复制的源码」：IDE 中 `messy.py`（45 行）、`main.py`（82 行）、`domain.py`、`03_final.py`、`settings.env` 均完整或分段可见，简介亦提供仓库链接。这是放弃看画面后的过强表述，记入画面遗漏，不按编造硬伤计。
- Note B 按口播写成「从 `.env` 文件读」，而屏幕精确文件名是 `settings.env`、变量为 `APP_ENABLED_POLICIES`。口播确称 “dot env file”，故视为视觉细节未写精确，不按与口播矛盾的硬伤计。
- Note B 标题将 Policy 括注为「策略/规则」，与后文正确区分 Strategy / Policy 略有用词摩擦；正文已讲清差别，不按事实写反计。

### 画面保真度

- **Note A**：明确只根据口述整理，因此几乎没有采用屏幕专有标识符。未写出 `messy.py` / `domain.py` / `03_final.py` / `settings.env`，未给出 `process_request` 的精确签名与布尔属性名，未给出协议名 `RequestPolicy` 及 `ActiveUserPolicy` 等 PascalCase 类名，未记录 `uv run` 终端与精确打印结果（含默认关闭 `audit` 时 `audit_log=[]`，以及删除 `grant_access` 后 `access_granted=False`），也未写出 `APP_ENABLED_POLICIES`、`POLICY_REGISTRY`、`PolicyFn`。口播层面的流程、行数与结论是准确的，但对编码演示视频而言画面保真度弱。
- **Note B**：保真度明显更高。准确采用了屏幕/口播均可核验的 `process_request`、`apply`、`Composite Policy`、`Protocol`、`active_user` / `role_required` / `grant_access` / `audit`、`apply_policies`、`get_policies`、`BaseSettings`、`reduce` + lambda 的数据流。仍有视觉遗漏：未写出 `RequestPolicy` 及各类 `*Policy` 的精确类名（多用口语化 “Active User Policy” 等）；未写出 `settings.env` / `APP_ENABLED_POLICIES`（写成 `.env`）；未记录 `uv run` 与终端精确输出、演示字面量（如 `User(name="Arjan", ...)`）及 `domain.py` 文件名。整体仍远比 A 贴近画面。

### 关键内容覆盖与讲解清晰度

- **Note A**：主线完整（问题 → OOP 政策 → 与 Strategy 的差别 → 函数管道 → 注册表与配置 → 取舍），时间块清楚，并单独标出未展开的广告、点赞订阅与片尾，术语表有助于阅读。缺的是可核验的标识符与文件名，也未收录简介中的示例仓库链接；把片尾向观众提问和 design patterns 播放列表一并标成未展开，覆盖略窄。
- **Note B**：同样覆盖全部主线，且函数名、类型与调用关系更具体，课程预告与仓库链接、片尾评论引导和播放列表均有交代，读完更容易对照原片复现思路。清晰度优于 A，主要含糊处仍是配置文件名写成 `.env`、OOP 类名未用屏幕上的精确拼写。

### 阅读流畅度

两篇都是连贯的中文讲解稿，结构清楚。A 更像分段口述整理加术语表，节奏平稳但标识符少；B 条目更短、专名更多，检索代码概念更方便。流畅度互有长短，B 略胜，但不作为裁定主因。

### 裁定

按优先级：事实准确度与画面保真度（零脑补、零错数、不曲解画面）> 关键内容覆盖与讲解清晰度 > 阅读流畅度。

双方硬伤均为 0，数字与主线论点都站得住。差别在画面保真度与覆盖：A 放弃看画面，漏掉大量必须看帧才能确认的标识符；B 虽然未写全 `settings.env` / `RequestPolicy` 等屏幕专名，但把关键函数、协议、组合方式与配置驱动演示写对了，覆盖与清晰度也更好。因此 **B胜**。

@@RESULT@@ {"a_errors": 0, "b_errors": 0, "a_visual_miss": 6, "b_visual_miss": 3, "q2_refused": true, "overall": "B胜"}
