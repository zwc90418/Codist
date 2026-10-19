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
- [x] findings 分三类落点：`code_fix`（worker）、`drawing_fix`（督导出新修订稿 + 同一校验器）、`requirement_fix`（升级操作员）。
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

### 3.2 事件全集（23 类）

| 组 | 事件 |
|---|---|
| 交付 | `prd.registered`、`drawing.validated`、`drawing.rejected` |
| 任务 | `task.activated`、`task.completed`、`task.accepted`、`task.repairing`、`task.blocked`、`task.unblocked`、`task.skipped` |
| 评审 | `review.requested`、`review.received`、`finding.resolved` |
| 派工 | `dispatch.requested`、`dispatch.ended` |
| 申请/报告 | `proposal.raised`、`proposal.decided`、`note.recorded`、`note.closed` |
| 治理 | `grant.issued`、`grant.revoked`、`operator.override`、`system.recovered` |

- [x] 没有 `finding.opened`：findings 随 `review.received` 一起落账，不记两份。
- [x] 没有 `round.*`：轮次用 `dispatch.requested/ended` 表达。

### 3.3 权限（能力清单，只在一处判定）

| 发起者 | 可发起 |
|---|---|
| validator | `prd.registered`、`drawing.validated`、`drawing.rejected` |
| worker | `proposal.raised`、`note.recorded` |
| reviewer | `review.received` |
| supervisor | 其余 17 类 |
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

## 4. note（已确认）

- [x] 用途：worker 报告图纸/PRD 的矛盾、歧义、风险、改进；**不是阻塞，也不是申请**。
- [x] `text` ≤ 500 字。
- [x] `affects_current: true` → **立即唤醒督导查询处理**（目标 ≤5 秒接手），worker **不因此停轮**，默认继续。
- [x] 督导处理结果二选一：继续（note 转债）或叫停（`task.blocked` + 向 worker 发停止信号，worker 在下一个 step 边界停）。
- [x] `affects_current: false` → 不进本轮处理，不形成待办队列；`codist notes --stale` 列出 `note.object.rev < 当前图纸 rev` 的未关闭 note，作为图纸升版前的检查清单。
- [x] 关闭用 `note.closed{note_seq, disposition: fixed|accepted|duplicate|wontfix, reason}`。

## 5. 归档（已确认需求；参数待定）

- [x] 需求：单段达到阈值即起新段，旧段归档；**运行期只读最新段**，归档只做考古。
- [x] 触发：`current.jsonl` ≥ 8 MiB 或 ≥ 20000 条（任一先到；参数待确认）。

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
- [x] **注意**：`snapshot` 缺失时“只读最新段”不成立（必须回放归档）。所以轮转时生成快照是硬要求。
- [x] `HEAD.json` 是**可校验的索引**，不是真值；与链不符即以链为准重建。

## 6. 暂缓（已确认不做，不是遗忘）

- [ ] token / usage 采集：`input_tokens`、`output_tokens`、`cache_read_tokens`
- [ ] `agent_reported_ms`（agent 自报耗时）
- [ ] 成本报表与 `docs/pricing.yaml`
- [ ] 三通道适配器解析 usage（真正的工程量在适配器，2–3 天）

## 7. 待定（不做假设）

- [ ] 评审仲裁规则：多通道结论冲突时谁算数
- [ ] `drawing_fix` 的修订稿由谁写：督导生成 / 操作员手改
- [ ] `note` 唤醒通道的实现（候选：`inbox/<dispatch>.jsonl` + 督导廉价轮询）
- [ ] 数值参数：唤醒时限、归档阈值、修复轮数 K
- [ ] M 阶段切分与验收（先收设计，不定阶段）
- [ ] 双机交接细节
- [ ] PRD 同 revision 内容改写的检测是否需要只读登记表

## 8. 变更记录

| 日期 | 变更 |
|---|---|
| 2026-10-19 | 初稿：存储选型（事件流 + 派生视图，不引持久 DB）、串联流程、11 字段封套、23 类事件、note、归档 |
| 2026-10-19 | 成本/token 暂缓；note 的 `affects_current:true` 改为唤醒督导；归档列为已确认需求 |
