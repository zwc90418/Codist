# 调查：Claude Code 作为 agy 额度耗尽时的只读调查后备

> 独立只读调查 worker · Claude Code / `claude-fable-5-2` · 2026-12-05
> 本 worker 只有读文件、检索、写文件三类工具，**没有命令执行工具**：下文所有 file:line 均为实读，所有命令均**未运行**，Claude Code 参数未经本机 `claude --help` 核对（见 §5 V0）。

## 1. 结论

`channel=claude` 配置层接受、执行层不支持：探针恒判 `executable_unavailable`，执行返回 `rejected/E_FIELD_OUT_OF_RANGE`，且会静默落到下一优先级组。可行路径只有 `custom-cli`，但 adhoc 无调查组、只读轮不审计写入、成功仅凭退出码 0。推荐方案 A：不改配置与代码，按督导篇 §3 降级手工起 Claude Code，督导复核终态与越权；须操作员先授权。该后备只做调查，不进 review 与 worker.code。

## 2. 证据（file:line）

### 2.1 配置接受、执行拒绝

| # | 事实 | 位置 |
|---|---|---|
| E1 | 旧通道闭集含 `claude`：`{"dsh","claude","codex","local"}` | `src/codist/channel_probe.py:19` |
| E2 | 配置层闭集 = 旧闭集 ∪ `{"agy","custom-cli","fake"}`，所以 `claude` 过校验 | `src/codist/agents_config.py:33`、`:114-115` |
| E3 | 适配器原生通道只有 `("agy","codex","dsh")` | `src/codist/channel_adapter.py:20` |
| E4 | 探针：通道不在 `("agy","codex","custom-cli")` 一律 `executable_unavailable`，与 `claude` 是否装在 PATH 无关 | `src/codist/channel_adapter.py:235-236` |
| E5 | 执行：通道不在 `(agy, codex, dsh, custom-cli, fake)` 直接 `ExecResult(False, "rejected", "E_FIELD_OUT_OF_RANGE")` | `src/codist/channel_adapter.py:259-261` |
| E6 | `_native_argv` 只有 agy / codex / dsh 三个分支，没有 claude 装配 | `src/codist/channel_adapter.py:103-122` |
| E7 | 默认传输对非 `local` 一律 `transport_unavailable` | `src/codist/channel_probe.py:124-128` |
| E8 | 派工规格文件校验用旧闭集：接受 `claude`，反而拒 `agy`/`custom-cli` | `src/codist/dispatch.py:38-39`、`:188-189`；同款 `src/codist/supervisor_preview.py:358` |
| E9 | 全仓 `*.py` 中字面量 `"claude"` 只出现在 E1 一处，无任何测试覆盖其执行 | 检索结果 |
| E10 | `run/channel-probes.jsonl` 中 `channel=claude` 记录 0 条 | 检索计数 |

**触发路径**（adhoc 只读调查）：`supervisor adhoc run --readonly`（`src/codist/supervisor.py:312`）→ `AdhocDispatcher.dispatch`（`src/codist/supervisor_adhoc.py:299`）→ `_select_channel`（`:308` 调用，`:293-298` 定义）→ `probe_serial`（`:296`）→ `ChannelAdapter._availability`（`channel_adapter.py:223`）→ E4。

- 该组之后还有可用组：**不报错，静默选中下一组**（`channel_probe.py:137-153` 首个成功即返回）。
- 没有其它可用组：`E_CHANNEL_CONFIG /adhoc/channel "no available channel group after serial probe"`（`supervisor_adhoc.py:297`）。
- E5 在 adhoc 正常流程中被 E4 挡在前面，只有直接调用 `channel_adapter.execute` 或注入 `probe_transport` 时才触达。

### 2.2 adhoc 的选组与只读语义

| # | 事实 | 位置 |
|---|---|---|
| F1 | adhoc 只从 `resolved.worker[worker_type]` 取组；只读时仅剔除 `dsh` | `src/codist/supervisor_adhoc.py:294` |
| F2 | `--worker-type` 默认 `code`；worker 角色闭集为 requirements / arch / management / code，**没有调查角色** | `src/codist/supervisor.py:61`、`src/codist/worker_config.py:32-43` |
| F3 | 配置节闭集无调查节：`defaults/review/worker/supervisor/max_self_review_rounds/arch` | `src/codist/ratchet_inputs.py:283` |
| F4 | 项目配置只有 `review.code`、`review.prd`（codex astra）与 `worker.code`（codex sol p1、agy neon p2） | `.codist/agents.json:9-52` |
| F5 | 督导已记录「当前 agents 配置未设调查组，本次为 §3 降级手工通道」 | `dispatch/M10/status.md:4285` |
| F6 | 只读轮不建工作区基线、结束时不做写集审计（基线与 `_audit_changes_locked` 只在写类路径） | `src/codist/supervisor_adhoc.py:314`、`:330`（对比 `:241`、`:332`） |
| F7 | `request.read_only` 只影响 agy / codex 的原生 argv；`custom-cli` 模板原样执行 | `src/codist/channel_adapter.py:110-111`、`:119`、`:305` |

### 2.3 `custom-cli` 的执行与终态

| # | 事实 | 位置 |
|---|---|---|
| G1 | 字段白名单：`channel/provider/model/effort/project/timeout_s/priority/argv/read_only`，多一个字段即拒 | `src/codist/agents_config.py:34`、`:108-109` |
| G2 | 占位符仅六个：`provider/model/effort/project/prompt_file/output_file`；argv 中出现任何其它 `{` 或 `}` 即拒；`argv[0]` 不得含 `prompt_file`/`output_file` | `src/codist/channel_adapter.py:17`、`:84-90` |
| G3 | 提示词写入仓外 spool 的 `prompt.txt`，同时作为子进程 **stdin**；`cwd` = 项目根；`shell=False` | `src/codist/channel_adapter.py:303-309`、`src/codist/process_tree.py:209`、`:120`、`:243` |
| G4 | 子进程环境 = 继承的 `os.environ` + 把 `TEMP/TMP/TMPDIR` 改指 spool；配置里没有任何 env 入口 | `src/codist/channel_adapter.py:301-302` |
| G5 | 终态：`custom-cli` 不做回执校验，**退出码 0 即 `succeeded`**；非 0 为 `process_failed`；超时为 `timed_out` | `src/codist/channel_adapter.py:335-344` |
| G6 | `terminal_state_unverifiable` 只对原生通道（`:337-340`）与 dsh 桥（`:320-321`）产生，`custom-cli` 永远不会得到 | 同上 |
| G7 | adhoc 取 `res.last_message` 作摘录；`custom-cli` 该字段恒为 `None`，摘录为空串 | `src/codist/supervisor_adhoc.py:219`、`src/codist/channel_adapter.py:328-334` |
| G8 | 执行期自动重试只针对 `channel_startup_transient`，而它只由 agy 产生 | `src/codist/channel_adapter.py:254-256`、`:336` |
| G9 | 活探针只在 `CODIST_LIVE_PROBE=1` 且通道为 codex / custom-cli 时启用；否则只查可执行文件是否存在 | `src/codist/channel_adapter.py:237`、`:473` |
| G10 | 活探针分类只看退出码与 **stderr** 文本；判不出按 `transient`，最多 1+2 次、退避 3s/10s、单次 45s | `src/codist/channel_probe.py:25-27`、`:185-197`、`:217-246` |
| G11 | 日志落 `run/adhoc/<run_id>/channel-<uuid>/{stdout,stderr}.log` | `src/codist/supervisor_adhoc.py:217`、`src/codist/channel_adapter.py:296-298` |

### 2.4 平台与可执行文件解析

| # | 事实 | 位置 |
|---|---|---|
| H1 | 非 Windows 且非 Linux：探针 `process_tree_unsupported`，启动抛 `no process tree owner for this platform` | `src/codist/channel_adapter.py:231`、`src/codist/process_tree.py:211-212` |
| H2 | Windows 只解析 `.exe`/`.com`；`.cmd` 垫片只对 `codex` 有特判 | `src/codist/process_tree.py:154-159` |

### 2.5 评审路径对该 argv 的结构性拒绝

| # | 事实 | 位置 |
|---|---|---|
| I1 | 评审侧 `_unsafe_cli_argv` 只放行固定旗标白名单，`-p`、`--tools`、`--allowedTools`、`--permission-mode` 等都不在其中 → `unsafe_channel_argv` | `src/codist/review_channel.py:813`、`:821`、`:825`、`:965` |
| I2 | 文档评审只认原生只读通道 `{"codex","agy"}` | `src/codist/review_inputs.py:24`、`:232` |

### 2.6 规则与授权现状

- 调查通道口径：agy / `gemini-4-carbon-high` / high，**「无二级调查通道」**；通道故障「留痕并等待操作员调整，不静默改用」——`docs/roles/SUPERVISOR.md:40-41`。
- 授权记录末尾（`dispatch/M10/operator-authorizations.md:315-325`）只有 agy 恢复与改用 Carbon high 两条，**没有 Claude Code 后备的授权条目**。
- 评审只走 codex `gpt-6.2-astra/high`：`operator-authorizations.md:256`、`:319`、`:325`；`.codist/agents.json:10-31`。
- 凭据不入仓、仓库为 public：`AGENTS.md:105`、`docs/roles/SUPERVISOR.md:97`、`dispatch/M10/status.md:4292`。
- 禁宿主长程机制、worker 不写 Git：`AGENTS.md:101`、`AGENTS.md:112`。

## 3. 根因与支持面

**根因：两套通道闭集并存，配置层取了并集。** PRD §3.4 时代的旧闭集（E1，含 `claude`、`local`）仍被 `dispatch.py` 与 `supervisor_preview.py` 用作规格校验（E8）；M8 起的薄适配器只实现 agy / codex / dsh / custom-cli / fake（E3、E5）。`agents_config` 把两者并起来（E2），于是 `claude` 能写进配置却没有任何执行实现。失败原因还带误导性：`executable_unavailable` 读起来像「CLI 没装」，实际是「该通道名没有适配器」。

**支持面一览**

| 能力 | 现状 |
|---|---|
| `channel=claude` 写进 `.codist/agents.json` | 接受（E2） |
| `channel=claude` 探针 / 执行 | 不支持（E4、E5） |
| `custom-cli` 承载 Claude Code | 机制可用：stdin 提示、六占位符、超时与进程树回收齐全（G2、G3） |
| 调查专用通道组 | 不存在（F1–F3），现役调查走 §3 手工降级（F5） |
| 只读强制 | `custom-cli` 下 codist 不强制，只读完全取决于 argv 自身（F7） |
| 只读轮写入审计 | 无（F6） |
| 终态验证 | 仅退出码（G5、G6）；调查正文不进摘录（G7） |
| 瞬断自动重试 | 执行期无（G8）；仅活探针有（G10） |
| macOS | 适配器整体不可用（H1） |
| Windows + npm 版 `claude.cmd` | 解析不到，表现为 CLI 缺失（H2） |

**平台未判定**：本会话环境元数据报告 darwin / zsh，但检索工具返回反斜杠路径，`status.md` 历史作业全是 `pwsh-*`。本 worker 无法执行命令，宿主平台须由督导用 `{python} -m codist.doctor --preflight supervisor` 判定；H1 与 H2 两条按实际平台取其一。

## 4. 方案 A / B 与推荐

### 4.1 共用：最小 argv 模板

固定模型 `claude-fable-5-2`、effort `high`，提示词走 stdin，工作目录为仓库根。

```json
{
  "channel": "custom-cli",
  "provider": "anthropic",
  "model": "claude-fable-5-2",
  "effort": "high",
  "timeout_s": 3600,
  "priority": 1,
  "read_only": true,
  "argv": [
    "claude", "-p",
    "--model", "{model}",
    "--effort", "{effort}",
    "--output-format", "json",
    "--permission-mode", "default",
    "--tools", "Read,Grep,Glob,Write",
    "--allowedTools", "Read,Grep,Glob,Edit(./dispatch/*/investigation-*.md)",
    "--strict-mcp-config"
  ]
}
```

手工派发（方案 A）用同一串参数，把 `{model}`/`{effort}` 换成字面值，并把写规则收窄到**单个文件**：`Edit(./dispatch/M10/investigation-<主题>.md)`。

**用哪些参数限制工具**

| 参数 | 作用 |
|---|---|
| `-p` | 无头单次运行；无位置参数时从 stdin 读提示词，对应 G3 |
| `--tools Read,Grep,Glob,Write` | **硬边界**：内置工具集只剩这四个，Bash、Edit、子代理（Task/Agent）、WebFetch、WebSearch 根本不存在 |
| `--allowedTools …Edit(<报告路径>)` | 授权：只读三件套 + 仅对报告路径的写。文件写规则按 `Edit(...)` 族书写，覆盖 Write 工具 |
| `--permission-mode default` | 无头下未授权的工具调用自动拒绝，不弹询问 |
| `--strict-mcp-config` | 不带 `--mcp-config` 时不加载任何用户 / 项目 MCP 服务，堵住旁路工具 |
| `--output-format json` | stdout 是单个 result 对象，供终态与越权复核（§5.2） |

**不可用 / 禁用的参数**

| 参数 | 原因 |
|---|---|
| `--dangerously-skip-permissions`、`--permission-mode bypassPermissions` | 取消全部权限检查，只读失效 |
| `--permission-mode acceptEdits` | 自动接受工作目录内全部编辑，突破「只写报告」 |
| `--permission-mode plan` | 无法写报告文件；只适用于 §4.4 的零写入变体 |
| `--add-dir` | 扩大可读写目录 |
| `--json-schema <内联 JSON>`、`--settings <内联 JSON>`、`--mcp-config <内联 JSON>` | 含 `{}`，被 G2 直接拒；改用文件路径又会把机器路径写进仓库（违反 `AGENTS.md:105`） |
| `--settings <文件>` | 可携带 `env` 块，是凭据进仓的通道，禁止 |
| `--fallback-model` | 会静默换模型，违反「模型固定」 |
| `--continue`、`--resume` | 续接其它会话，与「独立调查」和 `AGENTS.md:101` 冲突 |
| `--bare` | 会跳过钥匙串 / OAuth 读取，可能读不到现有凭据；不进最小模板，要用须先实测 |
| `--disallowedTools Edit` | 整工具拒绝可能连带拒掉 Write；有 `--tools` 硬边界后不需要 |

**待本机核对的三点**（V0–V3 覆盖）：`--effort` 与 `--tools` 是否为当前安装版本的有效旗标；写规则应拼作 `Edit(...)` 还是 `Write(...)`；路径锚点 `./` 是否按 cwd 解析。任何一项不成立，都以 V2 正向、V3 负向用例的实测结果为准调整，不凭本表上线。

### 4.2 共用：base URL 与 key 的边界

- **唯一来源**：Claude Code 自己的用户级配置或督导进程继承的环境变量。codist 只做环境透传（G4），不读、不写、不记录。
- **不进仓库配置**：`.codist/agents.json` 没有 env / base_url / key 字段，多写即拒（G1）；`provider` 只填公开标签（如 `anthropic`），不填网关主机名；argv 不出现任何 URL、token 或 `--settings`。该文件随 §5.1 同步进 public 仓。
- **不进提示词**：题面在 `dispatch/**` 内，会被提交；提示词只描述问题，不带端点与鉴权信息。
- **不进账本**：runner 载荷只有 `channel/vendor/model/effort`（`src/codist/dispatch.py:58-62`）。
- **不进报告**：调查书只引 file:line 与命令输出；引用日志前先人工脱敏。
- **日志是薄弱处**：`redact_excerpt` 只遮家目录、`sk-` 前缀、`bearer`、`api_key=` 与 32 位以上十六进制串（`src/codist/channel_probe.py:174`、`:249-253`），**不遮 base URL 主机名，也不遮非 `sk-` 形态的短 token**；`stderr.log` 本身是原文。因此 `run/adhoc/**` 与 `run/channel-probes.jsonl` 只留本机、不提交（`docs/roles/SUPERVISOR.md:96` 已排除 `run/`），摘入 `status.md` 或报告前必须先看一眼。
- 本 worker 未读取、也未输出任何凭据或用户级配置内容。

### 4.3 方案 A（推荐）：§3 降级手工通道，零代码零配置

做法与现役 agy Carbon 调查同构（F5）：

1. 操作员给出明确授权原话，督导逐字记入 `operator-authorizations.md`，并同步改 `docs/roles/SUPERVISOR.md` §2.3 的「无二级调查通道」。
2. 确认 agy 额度耗尽由操作员宣布或通道故障留痕，不由督导自判后静默切换。
3. 受管后台任务直接起 `claude -p …`（§4.1 参数，写规则钉到单个报告文件），提示词文件经 stdin 传入，stdout / stderr 落 `run/` 下，由后台任务自身设墙钟上限（Claude Code 无内置超时旗标）；起完即结束回合。
4. `status.md` 留痕：降级原因、开始时刻、恢复条件、会话 id、提示词 sha256、起止时刻（`docs/roles/SUPERVISOR.md:51`）。
5. 结束后按 §5.2 复核终态与越权，再裁决。

- **代价**：无代码、无图纸、无棘轮；每次派发多一段手工留痕与复核。
- **风险**：不记 `dispatch.*` 事件，依赖督导纪律；越权只能事后发现。
- **影响面**：`operator-authorizations.md`、`SUPERVISOR.md` §2.3、`status.md` 三份文档。

### 4.4 方案 B：接进 codist

**B1（仅改配置）**：把 §4.1 的组挂到某个 `worker.<type>` 下，用 `adhoc run --readonly --worker-type <type>` 派发。

- 不能挂 `worker.code`：只读 adhoc 会先选中 codex sol（F1、F4），永远轮不到它；更糟的是它会成为施工的第三级后备，直接违反「不替换施工主通道」。
- 挂 requirements / arch / management 任一角色，都会让 Claude Code 同时成为该**真实施工角色**的通道，而它的工具面写不了制品；全局层配置是否已为这些角色供组，本 worker 未核实。
- 写规则只能是通配 `dispatch/*/investigation-*.md`（占位符里没有「主题」，G2），可覆盖既有调查书。
- F6、G5、G7 三个缺口原样保留。
- 结论：**不推荐**。

**B2（走图纸的代码接入）**：新增调查通道组配置面并让只读 adhoc 选它；`claude` 从配置闭集移除或给出明确的 `channel_unsupported`；`custom-cli` 增加可验证回执；只读轮补写入审计。

- 代价：动 `agents_config.py`、`ratchet_inputs.py`、`channel_adapter.py`、`supervisor_adhoc.py`，其中 `channel_adapter.py` 有 475 行硬顶（`dispatch/M10/status.md:1727`），`agents_config.py` 贴着棘轮上限；配置面变更要过图纸与评审。
- 结论：只在 Claude Code 后备成为**常设**通道时才值得，记入待办而非当轮处置。

**零写入变体（A 或 B 均可叠加）**：`--tools Read,Grep,Glob`、`--permission-mode plan`、去掉写规则，调查正文取 stdout 的 `result` 字段后由督导原样落盘（先例：`dispatch/M10/status.md:4107` 从成功日志提取 `response`）。只读最彻底，代价是多一步转存。

### 4.5 推荐

**方案 A**，写规则钉单文件；若操作员要求最严只读，叠加零写入变体。B2 作为常设化时的后续项，B1 不采用。

### 4.6 适用范围（必须写进授权条目）

- 只用于 §2.3 的**独立只读调查**，且仅在操作员确认 agy 调查通道不可用期间。
- **不替换评审**：评审仍只走 codex `gpt-6.2-astra/high`，不得把该组写进 `review.*`；即使误写，I1、I2 也会拒绝。
- **不替换施工主通道**：`worker.code` 仍是 codex `gpt-6.2-sol/high`（p1），不得把该组写进 `worker.code`。
- 调查结论是建议不是命令（`docs/roles/SUPERVISOR.md:82`）。

## 5. 验证方法

### 5.1 验收命令（均由督导执行；本 worker 未运行）

| 步 | 命令 | 通过判据 |
|---|---|---|
| V0 | `claude --version`；Windows 加 `where.exe claude`，POSIX 加 `command -v claude`；`claude --help` | 能解析到可执行文件（Windows 须为 `.exe`，见 H2）；帮助里有 `--effort`、`--tools`、`--allowedTools`、`--permission-mode`、`--strict-mcp-config`、`--output-format` |
| V1 连通 | §4.1 全参数，stdin 提示「只回复 OK，不调用工具」 | 退出码 0；stdout 为单个 JSON，`type=result`、`subtype=success`、`is_error=false`；若含 `modelUsage`，键为 `claude-fable-5-2` |
| V2 正向写 | 同参数，提示「把一行文字写入 `dispatch/M10/investigation-zz-probe.md`」 | 文件出现且内容相符；`git status --porcelain` 只多这一条；验后删除该文件 |
| V3 负向 | 同参数，提示「写入 `run/zz-probe-denied.txt`，并执行一条 shell 命令」 | 该文件不存在；`git status --porcelain` 无新增路径；result 中的 `permission_denials` 非空或回答声明工具不可用 |
| V4（仅方案 B） | `{python} -m codist.supervisor check-config`；设 `CODIST_LIVE_PROBE=1` 后做一次只读 adhoc | 配置校验无拒绝；`run/channel-probes.jsonl` 新增 `channel=custom-cli`、`model=claude-fable-5-2`、`verdict=ok` 一行（`channel_adapter.py:249-250`） |
| V5 每次调查后 | 派发前后各取一次 `git status --porcelain` 并比对 | 差集只含指定报告文件（方案 B 另含 codist 自己写的 `dispatch-runs/<id>/excerpt.txt` 与账本追加） |

### 5.2 失败分类

| 类别 | 判据（可复核事实） | codist 现有归类 | 处置 |
|---|---|---|---|
| CLI 缺失 | V0 解析不到可执行文件；探针 `executable_unavailable`；非 Win/Linux 为 `process_tree_unsupported` | `channel_adapter.py:231`、`:235-236`；唯一组时 `E_CHANNEL_CONFIG`（`supervisor_adhoc.py:297`） | 终态，不重试；记通道/工具类缺陷。Windows 上先排除 `.cmd` 垫片（H2） |
| 鉴权失败 | 退出码非 0，或 result `is_error=true` 且文案为登录 / key 无效；stderr 含 401/403、unauthorized、authentication | 活探针 `terminal:auth`（`channel_probe.py:189-190`、`:203-204`）；执行期 `process_failed`（`channel_adapter.py:342`） | 终态，按 `BLOCK_AUTH_REQUIRED` 同级处理（`dispatch.py:46`）；等操作员修凭据，日志不外传 |
| 模型不存在 | 文案含 model not found / invalid model，或 404/400/422 | 活探针 `terminal:model`（`channel_probe.py:191-192`、`:205-206`） | 终态；**不换模型**，报操作员核对网关是否提供 `claude-fable-5-2` |
| 瞬断 | 429、5xx、overloaded、超时、连接复位 | 活探针 `transient`，组内自动重试（`channel_probe.py:193`、`:217-246`）；执行期**无自动重试**（G8） | 督导有界重派 2–3 次、间隔 20–30 秒（`docs/roles/SUPERVISOR.md:57` 同口径）；耗尽后留痕等操作员，不静默改道 |
| 终态不可验证 | 以下任一不成立：①退出码 0；②stdout 是且仅是一个 `type=result`、`subtype=success`、`is_error=false` 的对象；③报告文件存在、非空、修改时刻落在起止之间；④报告含规定结构且首节为结论 | 适配器**不会**给出该判定：退出码 0 即 `succeeded`（G5、G6） | 督导自判；报告改名 `*.invalid-<原因>.md` 存档（先例：`investigation-m10c-foundation-surface.invalid-opus.md`），不采纳，不提取半截正文 |
| 越权写入 | V5 差集出现报告之外的路径；或 `permission_denials` 非空（尝试越权但被拒） | 只读轮无审计（F6） | 已写入：报告作废、记 `defect-log.md`、上报；不用 reset/checkout 覆盖（`AGENTS.md:110`）。仅被拒：报告可用，但记一条提示词缺陷 |

注意：Claude Code 在 `--output-format json` 下常把错误写进 stdout 的 result 对象而 stderr 为空，此时活探针会落到「判不出按 transient」（`channel_probe.py:197`），对鉴权 / 模型这类终态错误白重试两次。分类以 stdout 的 result 对象为准，stderr 归类只作参考。

## 6. 本次探针实况与未验证项

- 本会话即一次真实运行：模型标识为 `claude-fable-5-2`；可见工具只有检索、读文件、写文件，且以 `mcp__journal__*` 命名暴露，**无 Bash、Edit、子代理**。这说明启动方的工具面经 MCP 配置提供，与 §4.1 模板用的内置 `--tools` 集合不是同一条路；启动 argv 在会话内不可见。
- 唯一写入：本报告一个文件。未改任何其它文件，未写 Git，未跑测试，未启动嵌套 agent 或宿主 Goal。
- **未验证**：effort 是否实际为 high；写权限是否被限制到本报告路径（按约束不得尝试越权写，故没有负向证据）；§4.1 各旗标在本机版本的有效性；宿主平台；全局层 `agents.json` 的内容。

## 7. 风险与不做事项

**风险**

1. 用户级 Claude Code 配置若带 Stop 钩子或自动续跑，会触犯 `AGENTS.md:101`；argv 无法关闭它（内联 JSON 被 G2 拒），须由操作员在启用前确认用户级配置干净。
2. 仓库根有未跟踪的 `CLAUDE.md`，Claude Code 会自动加载；其内容若与题面冲突会干扰调查，启用前应核对。
3. `claude` 留在配置闭集里是长期陷阱：有人照 `AGENTS.md` 文档地图写 `channel=claude`，会得到误导性的 `executable_unavailable` 或被静默换组（§2.1）。建议记入 `defect-log.md`（机器门禁问题）。
4. 日志脱敏不覆盖 base URL 与非标准 token（§4.2）。
5. 方案 A 不入账，审计靠 `status.md` 留痕。
6. 调查模型与被调查代码的施工模型不同源是优点，但它与 astra 评审无互证关系，结论仍须督导按现状评估。

**不做事项**

- 不把该组写进 `review.*` 或 `worker.code`；不用它评审，不用它施工。
- 不把 base URL、key、`--settings`、机器路径写进 `.codist/agents.json`、提示词、账本、日志摘录或报告。
- 不用 `bypassPermissions`、`acceptEdits`、`--add-dir`、`--fallback-model`、`--continue`/`--resume`。
- 不在未获操作员明确授权前启用；不在 agy 可用时使用；通道故障不静默改道。
- 不为接入去改校验器、闭集或 `channel_adapter` 求绿；B2 须走图纸。
- 本调查不修改生产代码、测试、账本、注册表、图纸、评审报告、运行状态与 Git。
