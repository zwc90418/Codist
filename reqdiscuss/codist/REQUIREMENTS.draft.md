# codist 需求记录（草稿）

> 状态：**草稿**。只记录已确认的需求与契约，不追求行文完整。
> 未定项集中在第 7 节，正文中不假装已决。
> 依据：`AGENTS.md` 三条硬规矩、`docs/HANDOFF.md`、2026-10-19 设计对话（存储选型、串联流程、账本契约、归档）。

## 0. 一句话

codist 的真值只有一份：append-only 的事件流水。任务树、状态、当前任务、进度全部是派生视图。查询可以像 SQL 一样方便，但任何视图都不得回写。

## 1. 存储（已确认）

- [x] 真值 = `ledger/` 下的 append-only JSONL，带 `prev_hash` 链。
- [x] 同一时刻只有一个物理写者（持文件锁的进程）。`actor` 只记**语义来源**，不记物理写者。
- [x] `status`、`current_task`、`progress`、`review 待处理` **不落盘**，由 `fold(events)` 派生。
- [x] 快照是可删缓存，不是真值；与链不一致即丢弃重建。
- [x] 不引入持久数据库参与判据。
- [x] 查询：`codist tasks`（表格/JSON）、`codist sql "<一条语句>"`（把 fold 结果与图纸依赖边载入 `:memory:`，跑完退出，不落盘）。
- [x] 四条禁止：持久 DB 不参与派工/开工/收口；不 ALTER、不迁移；不许 UPDATE 状态或 `current`；查询结果不回写。
- [x] 依赖边来自**图纸 json**（校验器独占写），状态来自**账本**，查询时 join；不在同一张可变表里混存。
- [x] 升级门槛：单段 ≥ 8 MiB 或 `tasks` 全量查询 > 200 ms 时，才考虑只读索引；顺序是先分片、再快照、最后才谈 SQLite。

### 1.1 大对象三层规则

| 层 | 内容 | 存哪 | 上限 |
|---|---|---|---|
| 事实 | commit、退出码、sha256、seq | 账本 payload | 引用级 |
| 判定 | verdict、reason code、findings、note 正文 | 账本 payload | 单条 ≤ 4 KB |
| 原文 | 报告、提示词、stdout、diff | 文件 + sha256 | 不进账本 |

- [x] **账本引用的任何路径，必须是已提交进 git 的仓库相对路径**；否则清理一次日志就永久失去可回放性。
- [x] diff 不进账本，用 `git show <commit>` 取。
- [x] 已落账的 commit 不允许 amend/rebase（否则审计链断）。
- [x] 大对象只存 `{path, sha256}` 引用。

## 2. 流程（已确认）

- [x] **串联**，不与施工并行：worker 派工 → `completed` → review 派工 → `accepted`；有 findings → `repairing` → 再 `completed` → 再 review。
- [x] 依赖门槛 = `accepted`（下一轮 worker 必须等上一任务评审清账）。
- [x] worker 只认 `current`，不读 `completed`/`accepted` 去挑任务。选下一个是督导的**全函数**：永远输出一个可执行任务，或一条带 `{code, object, rule}` 的阻塞；不允许空转。
- [x] 每个状态至少一条合法出口；没有出口的状态即设计缺陷。
- [x] 评审超时：重试 → 单通道兜底 → 仍无结论则 `review_stalled` 升级操作员；**绝不自动 accepted**。
- [x] 每任务修复轮数上限 K（默认 2），超出转 `blocked(repair_exhausted)`。
- [x] findings 分三类落点：`code_fix`（worker）、`drawing_fix`（用户指定通道的 worker，见 8.1；真要改图纸结构时，修订稿仍归督导 + 校验器）、`requirement_fix`（升级操作员）。
- [x] 串联的附带收益：评审输入天然不可变，不需要冻结投影 / worktree 归因。

## 3. 账本契约（已确认，成本相关项除外）

### 3.1 封套（11 字段，固定）

| 字段 | 说明 |
|---|---|
| `v` | 封套版本，固定 `1` |
| `seq` | 全局连续，从 1 起，不重用、不跳号，跨段不重置 |
| `event_id` | UUIDv7 |
| `type` | 封闭集合，见 3.2 |
| `at` | UTC ISO-8601 毫秒 |
| `actor` | `{role, id}`；role ∈ operator/supervisor/worker/reviewer/dispatch/validator/system |
| `object` | `{kind, id, rev?}`；kind ∈ task/prd/drawing/review/dispatch/proposal/grant/note/system |
| `cause_seq` | 直接触发的上一条事件；人发起的为 `null` |
| `payload` | 每类事件独立 |
| `prev_hash` | 上一条的 `hash`；首条为 64 个 `0` |
| `hash` | `sha256(canonical(v…prev_hash))`，不含自身 |

规范形：固定键序、LF、无 BOM、payload 内零时间戳（时间只由 `at` 表达）。

- [x] **唯一例外**：`prd.registered.payload.confirmed_at` 是操作员签名时间，属于签名事实而非事件时间；它保留为字符串，不被当作"第二个事件时间"使用。其余 payload 仍不得携带时间戳。

### 3.2 事件全集（29 类）

| 组 | 事件 |
|---|---|
| 交付 | `prd.registered`、`drawing.validated`、`drawing.rejected` |
| 任务 | `task.activated`、`task.completed`、`task.accepted`、`task.repairing`、`task.blocked`、`task.unblocked`、`task.skipped` |
| 评审 | `review.requested`、`review.received`、`finding.resolved`、`finding.disputed`、`finding.adjudicated` |
| 派工 | `dispatch.requested`、`dispatch.ended` |
| 申请/报告 | `proposal.raised`、`proposal.decided`、`note.recorded`、`note.closed` |
| 治理 | `grant.issued`、`grant.revoked`、`operator.override`、`system.recovered`、`loop.started`、`loop.stopped`、`escalation.raised`、`polish.requested` |

- [x] 没有 `finding.opened`：findings 随 `review.received` 一起落账，不记两份。
- [x] 没有 `round.*`：轮次用 `dispatch.requested/ended` 表达。

### 3.3 权限（能力清单，只在一处判定）

| 发起者 | 可发起 |
|---|---|
| validator | `prd.registered`、`drawing.validated`、`drawing.rejected` |
| worker | `proposal.raised`、`note.recorded`、`finding.disputed` |
| reviewer | `review.received` |
| supervisor | 其余 22 类 |
| operator | 只经 supervisor 落账，且必须带 `capability_ref` |

- [x] 物理写者永远只有一个；能力清单决定“谁可以让哪条事件发生”，在 append 前一处判定。
- [x] 越权即拒绝并留痕（拒绝本身也是一条事件）。

### 3.4 dispatch = 一次 agent 启动

| 字段（`dispatch.requested`） | 说明 |
|---|---|
| `dispatch_id` | 如 `D-014` |
| `kind` | `worker` / `review` |
| `target` | task id 或 review id |
| `runner` | `{channel: dsh|claude|codex, vendor, model}` |
| `timeout_s` | 硬超时，到点由督导判 `timeout` |
| `prompt` | `{template, path, sha256}`，提示词本身可审计 |
| `at` | 起点（封套） |

| 字段（`dispatch.ended`） | 说明 |
|---|---|
| `outcome` | `returned` / `timeout` / `error` |
| `exit_code` | int 或 null |
| `error_class` | `provider_overload` / `auth` / `crash` |
| `excerpt` | `{path, sha256}`，≤100 行，进 git |

- [x] 耗时 = `dispatch.ended.at - dispatch.requested.at`，**派生，不落盘**。
- [x] 通道与供应商属于 `runner`，不属于 `actor`；一次重派就是一条新 dispatch。
- [x] agent 自报耗时（`agent_reported_ms`）与墙上时间是两个事实，前者随成本项暂缓。

### 3.5 机器无关规则（所有哈希、指纹、路径共同遵守）

**内容哈希**（`prd_hash`、`drawing_hash`、`finding.fingerprint`、`package.hash`、`checklist.hash`）的输入里**不得出现**：

- 绝对路径、盘符、`~`、`..`；
- 主机名、用户名、机器 ID；
- 时间戳、文件 mtime、locale、换行风格（一律 LF）。

**路径**一律写成**仓库相对 POSIX**（`/` 分隔，无前导 `/`）。任何"看起来像路径"的字段（`locus.path`、`path_prefix`、`forbidden[]`、`report.path`、`evidence.receipt.path`）都按这条校验。

**命令**一律写 `{python} -m ...`：

- 落账与哈希里存的是**占位符形式**，执行时才替换成真实解释器；
- 不写裸 `python`、`py`、`pytest`，也不写 `C:\...\python.exe`；
- 违反即 `E_CMD_NOT_PORTABLE`（PRD / 图纸 / 评审三个校验器共用）。

**两类哈希，要求不同**：

| 类型 | 例子 | 是否要求跨机器复现 |
|---|---|---|
| 内容哈希 | `prd_hash`、`drawing_hash`、`fingerprint` | **是**：同一内容在任何机器上必须算出同一个值 |
| 证据哈希 | 事件 `hash`、`report_hash`、归档段 sha256 | 否：它们承诺"这份字节没被改过"，本身含时间与行为，不要求复现 |

- 事件 hash 覆盖 `at` 与 `actor`，属于历史事实；但 `actor.id` **不得写机器名**，用不透明 id（如 `wk-7f3a`）。
- `confirmation` 不参与被确认对象的哈希（PRD 的 `prd_hash`、图纸的 `drawing_hash` 都排除它），否则"重新签一次"会变成"内容变了"。

### 3.6 可迁移运行（机器无关的运行层）

**目标**：同一 git commit + 达标环境，任何机器 `git pull` 后不需要额外配置即可继续；机器之间不传状态文件。换机不是"交接"，是"在另一台机器上跑同一份仓库"。

**两个输入**：

- 仓库：代码、账本段、`prd/`、`drawings/`、`reviews/`、`codist.toml`（非机密）。
- 环境：Python ≥3.12、git、至少一个通道 CLI；用 DSH 时还要 endpoint 与凭据。

**依赖清单（`codist.doctor` 逐项判定）**：

| 项 | 何时必需 | 缺失时 |
|---|---|---|
| Python ≥3.12 | 总是 | 拒绝启动 |
| git | 总是（账本引用要能解析） | 拒绝启动 |
| ≥1 个通道 CLI | 总是 | 拒绝启动 |
| 通道凭据 | 用哪个通道就要哪个 | 该通道标 unavailable |
| `DSH_API_URL` / `DSH_TOKEN` | 用 dsh 通道时 | dsh 标 unavailable |
| 工作区可写 | 总是 | 拒绝启动 |

- [x] **解释器只有一处解析**：`{python}` 在执行时替换为 `sys.executable`；`CODIST_PYTHON` 可显式覆盖；启动器是唯一允许搜索解释器的地方。落账与哈希里永远只存 `{python}`。
- [x] **配置分两层**：项目根 `codist.toml` 进 git，只放非机密（通道优先级与组、预算、超时、轮询间隔）；机密只走环境变量，不落盘、不进账本、不进报告。启动时加载并校验，非法即拒绝启动；`doctor --json` 输出生效摘要，机密只显示 set/unset。
- [x] **DSH 端点不写死**：端口因机而异，只从 `DSH_API_URL` 或 DSH runtime 文件发现；`doctor` 检查可达性，401 视为凭据缺项。
- [x] **命令 argv 化**：命令字符串按 POSIX 词法拆成 argv，`{python}` 先替换，`shell=False`，禁止管道、重定向与变量展开。
- [x] **锁交给 OS**：写锁用 `fcntl.flock`（POSIX）/ `msvcrt.locking`（Windows），进程崩溃自动释放；不写 pid 文件；不支持网络盘。
- [x] **入口零安装**：仓库带 `bin/codist` 与 `bin/codist.cmd`，内部解析解释器、设 `PYTHONPATH=src` 后执行 `-m codist`；`pip install .` 是可选项。
- [x] **v1 分发形态**：工具 clone 一次、项目 clone 一次；项目仓库不 vendor 工具。
- [x] **仓库卫生**：`portability check --all` 扫描仓库内绝对路径、盘符、家目录与 token 前缀；机器路径、主机名、凭据一律不得入库。

## 4. note（已确认）

- [x] 用途：worker 报告图纸/PRD 的矛盾、歧义、风险、改进；**不是阻塞，也不是申请**。
- [x] `text` ≤ 500 字。
- [x] `affects_current: true` → **立即唤醒督导查询处理**（目标 ≤5 秒接手），worker **不因此停轮**，默认继续。
- [x] 督导处理结果二选一：继续（note 转债）或叫停（`task.blocked` + 向 worker 发停止信号，worker 在下一个 step 边界停）。
- [x] `affects_current: false` → 不进本轮处理，不形成待办队列；`codist notes --stale` 列出 `note.object.rev < 当前图纸 rev` 的未关闭 note，作为图纸升版前的检查清单。
- [x] 关闭用 `note.closed{note_seq, disposition: fixed|accepted|duplicate|wontfix, reason}`。
- [x] 唤醒通道：督导按 `mtime/size` 轮询 `inbox/<dispatch>.jsonl`（≤1 s，**零 token**）；DSH 只负责起会话 / 投一条消息 / 收结果；叫停走 `inbox/<dispatch>.stop`。

## 5. 归档（已确认需求；参数待定）

- [x] 需求：单段达到阈值即起新段，旧段归档；**运行期只读最新段**，归档只做考古。
- [x] 触发：`current.jsonl` ≥ 8 MiB 或 ≥ 20000 条（任一先到；已定）。

```
ledger/current.jsonl              活动段（运行期唯一被读的事件文件）
ledger/HEAD.json                  段边界索引 {seg, first_seq, last_seq, head_hash, snapshot_seq}
ledger/snapshot.json              fold 到 snapshot_seq 的缓存
ledger/archive/seg-000123.jsonl   归档段，只读，永不自动删除
ledger/archive/index.json         [{seg, first_seq, last_seq, head_hash, bytes, sha256}]
```

- [x] 链跨段连续：新段首条 `prev_hash` = 旧段 `head_hash`；`seq` 继续递增。
- [x] 轮转步骤：写快照 → 旧段 rename 进 archive → 更新 index → 更新 HEAD → 新建空 current。
- [x] 启动自检三条：`snapshot.seq == HEAD.last_seq` 且 hash 一致；`current` 首条 `prev_hash == HEAD.head_hash` 且 seq 从 `last_seq+1` 连续；任一不满足 → `verify --full`（含归档）重建，并追加 `system.recovered`。
- [x] **冷启动不是损坏**：`HEAD.json` / `snapshot.json` 缺失（新机器首次运行、缓存被删）→ 静默全量重建，**不写** `system.recovered`；只有 HEAD 存在但与链不符才按上一条恢复。缓存不进 git（见 §3.6）。
- [x] **注意**：`snapshot` 缺失时“只读最新段”不成立（必须回放归档）；冷启动重建后会生成快照。所以轮转时生成快照仍是硬要求。
- [x] `HEAD.json` 是**可校验的索引**，不是真值；与链不符即以链为准重建。

## 6. 暂缓（已确认不做，不是遗忘）

- [ ] token / usage 采集：`input_tokens`、`output_tokens`、`cache_read_tokens`
- [ ] `agent_reported_ms`（agent 自报耗时）
- [ ] 成本报表与 `docs/pricing.yaml`
- [ ] 三通道适配器解析 usage（真正的工程量在适配器，2–3 天）

## 7. 已定（2026-10-20）

| # | 原待定项 | 决定 |
|---|---|---|
| 1 | M 阶段切分与验收 | 按 `docs/HANDOFF.md` 的 M1–M4；PRD 的 acceptance 是最终口径，里程碑只定顺序 |
| 2 | 双机交接细节 | 改为**可迁移运行**（§3.6）：不传状态文件，换机 = 同一 commit + 达标环境 + `git pull` |
| 3 | PRD 同 revision 改写检测 | 需要只读登记表 `prd/REGISTRY.json`，只追加；已由 PRD 契约 §6.2 覆盖 |

## 8. review（草稿，含两处待确认）

### 8.1 六条需求

| # | 需求 | 落法 |
|---|---|---|
| R1 | DSH/codex/claude 三通道；循环启动测连通性；仅 1 通道可用提示阻塞风险 | `<channel> --version` 探测（**零 token**）；0 通道拒绝启动；`loop.started` 带 `degraded` 标记 |
| R2 | 通道优先级；每通道 ≤3 组（供应商/模型/思考强度）→ 最多 9 路径；worker 同构 | 展开顺序 = 通道优先级 → 组内优先级；**按顺序串行尝试，不是并行投票** |
| R3 | 每组合最多 2 次；仍失败唤醒督导；授权内有界重试 / 稍后再试 | 受总预算约束（见 8.4） |
| R4 | `drawing_fix` 由用户指定通道的 worker 实施；worker 可 argue；督导查验后可判假 / 调整 | 争议落账：`finding.disputed` → `finding.adjudicated`；报告原文不改 |
| R5 | 同一 finding 修一遍仍 p2+ → 唤醒督导决定是否 repair | 需要 finding 指纹（见 8.2） |
| R6 | repair 由 worker 模型自主判断；可加督导授权防滥用 | **判断 + 申请归 worker；批准可自动；落笔归督导 + 校验器**。原话"自主决定"不含改图纸 |

- [x] 三通道是**回退链**（按优先级逐个试，第一个有效结论算数），不是三路互检。上一轮"三通道冲突谁算数"的问题因此消失。
- 待确认 1：R4 的 `drawing_fix`，worker 是"执行图纸要求的修复"，还是"产出图纸修订稿"？后者不可能给 worker（硬规矩 1）。

### 8.2 裁决（D1 = 进程 + 受限裁判）

原则：① 裁判只对**既有 finding** 出三个动词，不重新评审；② 机器先筛，LLM 只判"活的"争议；③ 每个等待点必须有默认值；④ 争议不改变任务状态；⑤ 一条 finding 只允许一次 dispute，裁决终局；⑥ 人工 override 常开。

| 段 | 输入 | 输出 | 耗时 | 失败时 |
|---|---|---|---|---|
| ① 机械筛 | finding + commit 变更集 + write_set + 码表 | `dismissed(mechanical)` 或进入 ② | 0 | — |
| ② 裁判 | 只读证据包（diff、任务合同、worker argue、相关文件） | `upheld` / `dismissed` / `adjusted`（改 severity / locus / scope） | ≤120 s | **默认 `upheld`** |
| ③ 人工 | 全量证据 | `operator.override` | 随时 | — |

- [x] 裁判必须与产出该 finding 的通道**不同**；裁判 runner 用独立优先级表。
- [x] 默认 `upheld` 的理由：dismiss 错了 = 真缺陷静默放过（等同伪造证据）；upheld 错了 = 多修一轮，且会被再次 argue 回来。
- [x] 解析失败 / 裁判无通道可用 → `upheld`，标 `adjudicator_unavailable`，**不阻塞任务**。
- [x] 同指纹第二次争议 → 直接升级操作员，不再花裁判时间。
- [x] 允许 `need_more` 补一次只读证据后重判，上限 1 轮。

### 8.3 severity

| 级 | 含义 | 处置 |
|---|---|---|
| p0 | 阻塞：错误行为、数据损坏、安全 | 立刻修，阻塞 accepted |
| p1 | 严重：功能不正确 | 本轮必修，阻塞 accepted |
| p2 | **问题**：需要修复，但可延后 | 不阻塞 accepted，进待修债务，项目收口前必须清 |
| p3 | **优化建议**（命名、可读性、可选重构） | **是 finding 但不阻塞**：归档可检索，可随时用 `polish.requested` 派工处理 |

- [x] findings 四级齐全；只有 p0/p1 阻塞 accepted，p2 记债、p3 归档可检索（详见 `reqdiscuss/codist/REVIEW.draft.md`）。

### 8.4 预算（D3）

| 对象 | 单组合 | 总预算 | 超出 |
|---|---|---|---|
| review | ≤2 次 | **≤6 次尝试 或 15 分钟**（先到即停） | `review_stalled` → 操作员 |
| worker | — | **≤3 次尝试 或 90 分钟** | `task.blocked` → 操作员 |

- [x] 9 条路径是候选表，不是都试一遍；总预算优先于组合数。
- [x] worker 重试从上一个 commit 续跑；换通道时重新派同一份合同。

### 8.5 数据增量

- `+6` 事件：`finding.disputed`、`finding.adjudicated`、`loop.started`、`loop.stopped`、`escalation.raised`、`polish.requested`（共 29 类）。
- `review.received` 的 finding 增加 `fingerprint{codes, locus, category}` 与 `recurrence_of`。

> 待确认 2：裁判超时默认 `upheld`、一条 finding 只允许一次 dispute —— 这两条默认值是否接受。

## 9. 变更记录

| 日期 | 变更 |
|---|---|
| 2026-10-19 | 初稿：存储选型（事件流 + 派生视图，不引持久 DB）、串联流程、11 字段封套、23 类事件、note、归档 |
| 2026-10-19 | 成本/token 暂缓；note 的 `affects_current:true` 改为唤醒督导；归档列为已确认需求 |
| 2026-10-19 | review：三通道为回退链（非投票）；九路径 + 总预算；裁判三段式（默认 `upheld`）；severity p0–p3（p3 落 note）；+4 事件（27 类） |
| 2026-10-19 | 新增 §3.5 机器无关规则；`actor.id` 不含机器名 |
| 2026-10-20 | 新增 §3.6 可迁移运行（解释器/配置/端点/argv/锁/启动器/扫描）；§5 区分冷启动与损坏；§7 三项落定 |
| 2026-10-20 | §3.1 增加唯一例外：`prd.registered.payload.confirmed_at` 是签名事实，不算第二个事件时间 |
