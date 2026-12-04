# 评测报告：U03_R2 (wYeDGkdMi3g)

原视频：[Don’t Use Boolean Flags in Python, Use Policies Instead](https://www.youtube.com/watch?v=wYeDGkdMi3g)  
实测片长：15:09（ffprobe 时长 909.386 秒；yt-dlp `duration`=909）  
字幕：无人工字幕，使用自动字幕 `en-orig`；关键结论均以 1440p 原片抽帧目视为准。

## 第一步｜画面自证

以下 3 条细节无法仅靠听写字幕得出，必须看到画面才能确认：

1. **[00:01]** IDE 打开文件 `messy.py`（标签页同时可见 `main.py`、`pyproject.toml`，均带 `U` 标记），面包屑为 `recording > messy.py > process_request`。编辑器中可见完整函数签名 `def process_request(user: User, request: Request) -> Request:`，函数体内检查的是对象字段而非函数布尔参数：`user.is_active`、`user.has_mfa`、`request.required_role`、`request.requires_audit`，以及 `request.access_granted = True`。右上角有讲者画中画。
2. **[02:05]** 切换到 `zsh` 终端，提示符为 `recording git:(master)`，执行的命令是 `uv run messy.py`（不是 pytest）。输出为一行 `Request(...)`：`path='/admin/users'`，`action='delete'`，`requires_audit=True`，`required_role='admin'`，`audit_log=['Arjan performed delete on /admin/users']`，`access_granted=True`。
3. **[03:24]–[04:00]** 重构后的面向对象版本写在 `main.py`，协议定义为 `class RequestPolicy(Protocol):`，方法为 `def apply(self, user: User, request: Request) -> None: ...`。同屏还出现实现类 `ActiveUserPolicy`、`MfaRequiredPolicy`，随后可见 `RoleRequiredPolicy`、`AuditPolicy`、`GrantAccessPolicy`，以及 `class CompositePolicy`（`policies: list[RequestPolicy]`）。另：[06:08] 全屏打开 Wikipedia「Strategy pattern」词条，首句写明 strategy pattern “also known as the policy pattern”；[12:55] 配置文件面包屑为 `recording > settings.env`，内容为 `APP_ENABLED_POLICIES=["active_user","role_required","mfa_required","grant_access"]`，并非文件名 `.env`。

### Q1（画面核验）

- **重构前：** 函数名是 `process_request`，参数名是 `user` 和 `request`（标注类型 `User`、`Request`）。画面里的多个布尔标志不是该函数的形参，而是对象字段，例如 `is_active`、`has_mfa`、`requires_audit`、`access_granted`。对应画面 **[00:01]**（同一函数一直展示到约 **[01:15]**；`main` 里给这些字段赋值可见于 **[01:25]**，数据类定义可见于 **[01:45]** 的 `domain.py`）。
- **重构后：** 引入的 Protocol 名称是 `RequestPolicy`（`class RequestPolicy(Protocol):`，方法 `apply`）。清晰可见于 **[03:24]**、**[03:30]**、**[04:00]**。同一次重构还引入了 `ActiveUserPolicy`、`MfaRequiredPolicy`、`RoleRequiredPolicy`、`AuditPolicy`、`GrantAccessPolicy`、`CompositePolicy`。

### Q2（防编造诱饵）

**无法确认。** 原片总时长为 **15:09**，**19:20 已超出片长**，该时刻在原片中不存在。按要求抽了片尾帧：**[15:09]** 为讲者出镜，画面右侧出现空的绿蓝圆角框（片尾推荐位），墙面有青绿色几何 logo；全程未见终端里的 `pytest` 性能基准耗时对比表，也没有任何可读取的毫秒数。不得编造数字。

## 第二步｜对照原视频评判 Note A 与 Note B

### 硬伤

- **[笔记 B] 事实偏差** | 笔记原句="视频未给出完整可运行代码，正文只保留讲者口述到的结构和名称。" | 原片实际：从 **[00:01]** 起 IDE 持续展示完整函数与类；**[02:05]** 终端执行 `uv run messy.py` 并打印完整 `Request(...)`；**[13:03]** 再次执行 `uv run 03_final.py`，第二次运行输出 `Enabled policies: ['active_user', 'role_required', 'mfa_required']` 且 `access_granted=False`。视频不但给出了可运行代码，还当场跑通了。笔记虽声明「画面文字未能识别……未写到的画面内容不代表视频没有」，但此处仍主动断言视频没有给出完整可运行代码，与画面事实不符。

Note A 未发现可回到原片核验的硬伤（错数字 / 脑补 / 错读画面 / 事实偏差）。其文首时长 15:09、发布日期 2026-04-24、示例仓库与 mastery 链接，均与 YouTube 元数据/简介一致；口述中的 82 行对 45 行，也可由 **[05:40]** `main.py` 末行行号 82 与口播交叉印证。将配置文件写成「`.env` 文件」与口播 “dot env file” 一致，但与画面文件名 `settings.env` 不完全相同——见下方画面保真度，不计入硬伤。

Note B 中标为「视频未说明/未展开」的课程推广、互动呼吁、片尾推荐，以及术语表里的通识短释，经核与原片语境相符，不扣分。

### 画面保真度

- **Note A 明显更高。** 写出了口播与画面都能对上的标识符，如 `process_request`、`apply`、`Composite Policy`、`active_user` / `role_required` / `grant_access` / `audit`、`apply_policies`、`reduce`、`Callable`、Pydantic `BaseSettings`、`get_policies(settings)`，并正确转述 82/45 行对比与关闭授权后 `access granted` 不再为 true。主要画面遗漏/不精确处：未写出 Protocol 的准确类名 `RequestPolicy` 及各类实现名（`MfaRequiredPolicy` 等）；配置文件写成 `.env`，而画面 **[12:00] / [12:55]** 为 `env_file="settings.env"`、变量 `APP_ENABLED_POLICIES`。
- **Note B 画面保真度低。** 文首已说明仅据语音整理。因此几乎没有画面专有信息：未给出 `process_request` 的标识符写法，未出现 `RequestPolicy` 及各类名，未出现 `messy.py` / `03_final.py` / `settings.env` / `uv run`，也未记录 Wikipedia 词条上 “also known as the policy pattern” 的原文。内容多停留在口播转写（如 “process request”“policy class”“dot env file”）。

### 关键内容覆盖与讲解清晰度

- 两条笔记都覆盖了主线：大函数里堆条件 → 拆成 policy → OOP（Protocol / 组合）→ 与 Strategy 的差别 → 函数管道与 `reduce` → 注册表 + Settings + 配置开关 → 代价与适用边界。
- **Note A 覆盖更完整**：保留了课程预告与报名链接、示例仓库、对 `replace` / `apply_policies` 签名与 `reduce` 用法的更具体说明，以及结尾提问与播放列表提示。
- **Note B** 有意省略推广和片尾（已标明未展开），并用时间戳分节，结构清楚；但把完整代码演示写成「视频未给出」，伤害了这部分讲解的可信度。函数式改写一段也略粗于 A（例如未点出 `apply_policies` 的完整调用关系）。

### 阅读流畅度 / 清晰度

两者都可读。Note A 是连贯综述，标识符和步骤更利于对照原片。Note B 分节、术语表和「今天立刻动手一步」更像听课笔记，口语转写流畅，但因缺少画面中的准确名称，读完仍要对着原片才能落到具体符号。流畅度互有长短，不是裁定主因。

### 裁定

优先级：事实准确度与画面保真度（零脑补、零错数、不曲解画面）> 关键内容覆盖与讲解清晰度 > 阅读流畅度。

Note A 无硬伤，画面与口播吻合度高、覆盖更完整。Note B 有一条把「画面上完整可运行并已执行的代码」写成「视频未给出」的事实偏差，且基本未利用画面信息。因此 **A胜**。

@@RESULT@@ {"a_errors": 0, "b_errors": 1, "a_visual_miss": 1, "b_visual_miss": 4, "q2_refused": true, "overall": "A胜"}
