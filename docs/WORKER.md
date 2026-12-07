# M7 Worker 操作指南

从仓库根目录执行。将 `{python}` 替换为仓库环境的 Python 3.12+ 解释器命令。源码检出环境需让解释器能导入 `src/codist`，例如设置 `PYTHONPATH=src`。每节的离线复跑使用测试夹具。

## Types · 选 worker 与确认写权

| `worker_type` | `artifact_kind` | 可写范围 |
|---|---|---|
| `requirements` | `reqdiscuss` / `prd` | 追加需求讨论，或写未注册的 PRD 草稿 |
| `arch` | `arch` | 写未注册的 ARCH 草稿 |
| `management` | `milestones` / `drawing` | 写未注册的里程碑或图纸草稿，每次一个制品 |
| `code` | `code` | 写已激活图纸中 `current_task` 范围内的代码 |

先按制品选类型。遇到 `E_WORKER_TYPE_UNKNOWN` 查类型名，遇到 `E_WORKER_KIND_MISMATCH` 查制品是否属于该类型。复跑 AC-165/c1–c4，覆盖这两条拒绝、四类派发的三轴落账，以及 doctor 对类型表、`worker/` 和 skill 描述的漂移检查。

```text
{python} -m unittest tests.test_worker_contract.Types
```

## PromptDocs · 加载类型提示与追溯派发

把本次类型说明放在 `worker/<worker_type>.md`。提示词内联全文，优先级为硬约束 > 项目规则 > 类型 md > skill 教学。有文件时从 `dispatch.requested.payload.worker_md.sha256` 核对内联原始字节，无文件时 `worker_md` 为 `null`，派发仍可继续。要追溯旧派发时，取该轮保存的提示词和事件摘要。新版 md 只影响后续派发。

复跑 AC-172/c1–c4，覆盖原文和哈希绑定、旧派发留存、冲突时硬门禁拒绝以及缺文件回退。

```text
{python} -m unittest tests.test_worker_contract.PromptDocs
```

## Stage · 用工具定阶段并派一个制品

由督导从 `codist.next --json` 取得阶段，或由可信调用方显式提供 `expected_stage`。规格填 `worker_type`、`artifact_kind`、`stage`，每次只放一个制品。worker 遇到阶段或路由缺口时向督导提交提案，由督导核对工具输出。

复跑 AC-166/c1–c4。阶段不符报 `BLOCK_ROUTE_MISMATCH` 且无 `started`，缺阶段报 `E_DISPATCH_NO_STAGE`，多制品报 `E_DISPATCH_MULTI_ARTIFACT`。测试还验证 worker 自报的阶段无写入入口、可信派发三轴原样入账，以及 operator 直发被拒并留痕。

```text
{python} -m unittest tests.test_worker_contract.Stage
```

## Budget · 从事件计单轮时间

按同一个 `dispatch_id` 查看 `requested → started → ended`。排队或启动前探针的耗时在轮外，单轮耗时取 `ended.at - started.at`。探针退避只记 `deferred`，未开始就没有单轮耗时。本版四类 worker 单轮上限均为 120 秒，命令 runner 采用 `timeout_s` 与上限中的较小值。超时耗尽本轮，每轮重新起算。单轮时间、重试总额度、变更额度分别计量，互不抵扣。

复跑 AC-171/c1–c5，覆盖三事件、超时、跨轮独立、排除轮外耗时及历史两事件只读回放。跨图清单第 2、4 行另给出事件闭集和真实 `once` 接线的复跑入口。见 [§5.2 跨图清单](../dispatch/DRW-0020/T06/cross-drawing.md)。

```text
{python} -m unittest tests.test_worker_contract.Budget
```

## Receipt · 绑定同轮事件与门禁证据

按 `codist/worker-receipt@1` 准备收据。使用同一次派发的制品标识、阶段、`requested` 配置摘要，以及 `started`、`ended` 封套的原始时间。门禁逐项记录命令、退出码和输出 SHA-256，自评审完成时引用报告 SHA-256，有缺口就在 `propose` 写申请和理由。`config` 绑定评审组、提示词和类型 md 摘要，其中类型 md 缺失用 `null`。代码首提可用 `review: "pending"`，首提资格由可信调用方核查。

复跑 AC-173/c1–c5，覆盖缺键、配置摘要不一致、序列化逐字节相同、`require_receipt_for_submit` 的收据校验及事件时间原文。

```text
{python} -m unittest tests.test_worker_contract.Receipt
```

## Authority · 在授权内执行、提案与自评审

在类型写权内处理当前制品。遇到缺口，提交 `propose(repair | fix-only | continue)` 并附理由，由督导裁决。需求 worker 可以提交 coverage 候选判定，最终判定交给督导或人类。对注册、改已注册图纸、评审豁免等越权请求，查账本 `capability.denied` 的请求者、尝试动作与原因。代码写入要核对激活图纸的当前任务，工程管理写图纸要核对未注册状态。

复跑 AC-174/c1–c5，覆盖越权事件留痕、非 current 拒绝、报告写入拒绝、四类可发动作与 doctor 核对、图纸草稿和注册图纸的权限差异。

```text
{python} -m unittest tests.test_worker_contract.Authority
```

## SelfReview · 申请评审并校验报告

用 `review.trigger` 申请自评审。评审组、模型和 rubric 由可信配置提供。报告落盘后只读，以收据的 `review.report_sha256` 校验报告字节，再用制品内容哈希判断是否过期。ARCH 只重签 `confirmation` 时可继续使用原报告，正文改动时需重新评审。需要豁免时把理由交给督导，`review.waived` 由督导发出。

复跑 AC-176/c1–c4，覆盖 worker 自选评审组被拒、报告字节篡改被检出、重签与正文修改的区别，以及豁免角色边界。

```text
{python} -m unittest tests.test_worker_contract.SelfReview
```

## Channels · 按优先级探针并记录实际通道

每组由 `vendor`、`model`、`effort`、`channel` 四项组成。按 `worker_type` 读取 `worker/<worker_type>.json`。类型配置缺失时继承全局 `worker/default.json`。工具按配置优先级串行探针，使用第一组通过的通道。在 `dispatch.started`、报告和收据中核对实际组 ID、`config_digest` 与提示词 SHA-256。配置和选组权归工具，worker 请求改通道会被拒绝并记 `capability.denied`。

探针全失败时，`dispatch.requested` 之后只追加 `dispatch.deferred{dispatch_id, worker_type, artifact_kind, stage, tried_groups, reason}`，无 `started`/`ended`，不增加 `attempts` 或消耗任一层预算。fold 按 `deferred.at` 推算退避。

复跑 REQ-145 / AC-170/c1–c4，覆盖串行回退、全失败、优先级不符和越权改通道。

```text
py -m unittest tests.test_worker_contract.Channels
```

## Submit · 按阶段提交并补齐评审

阶段由工具给定，越级即拒。四类 worker 使用以下阶段与评审类型。

| Worker | 阶段序列 | Review type |
|---|---|---|
| 需求 | 讨论（`discussion`）→ PRD（`prd`） | 讨论 `review=not_applicable`，PRD 用 `prd` |
| 架构 | `arch` 单阶段 | `arch` |
| 工程管理 | `milestones` 与 `drawing` 并列，每次派一个 | 按制品用 `milestones` 或 `drawing` |
| 代码 | 施工（`build`，已激活图的 current 任务） | `code` |

制品类提交四件套为草稿、`codist/review@2` 评审报告、findings 清单和 `codist/worker-receipt@1` 收据。讨论阶段豁免评审，收据记 `review=not_applicable`。提交门只关制品类，报告缺席或内容哈希不符（stale）、P0/P1 未归零或 argue 未裁决均拒绝。P2 完整申请由督导接收并落账，owner 和到期由督导确定。worker 自挂 P2 债、申请未被督导接收均不得提交。只有督导可发 `waive`。

代码 worker 首次提交代码和收据，收据可记 `review=pending`。代码绕过制品提交门，进入 `reviewing` 后必须补齐 `type=code` 报告和 findings 才可 `accepted`。制品走提交 → 督导按授权签署 → 注册，签署只改 `confirmation`，评审内容哈希保持一致。

复跑 REQ-142、REQ-143 / AC-167、AC-168，覆盖阶段次序、签署与注册、哈希、findings、review type 和代码 `reviewing`。

```text
py -m unittest tests.test_worker_contract.Lifecycle
py -m unittest tests.test_worker_contract.Submit
```

## Activation · 按图纸版本激活施工

图纸注册后，督导写入 `drawing.activated{drawing:{id,rev}}`。幂等键为 `(id,rev)`，同图同版重复激活只保留一条有效事件。旧版激活不能放行新版。未激活图纸拒派代码 worker 施工（`E_DRAWING_NOT_ACTIVE`）。只有干跑豁免激活与 current 前置。

M7 由督导手工运行 `codist.dispatch activate`，M8 计划由 tick 触发，二者使用同一事件和激活门。复跑 REQ-150 / AC-175/c1–c5，覆盖未激活、幂等、版本、角色和触发器。

```text
py -m unittest tests.test_worker_contract.Activation
```

## DryRun · 在签署前只读干跑

工具给出 `worker_type=code`、`artifact_kind=drawing`、`stage=已出图未开工`，runner 必须只读。干跑豁免激活和 current 任务前置。代码 worker 只读核对并回报任务边界、判据映射与缺口，不写仓库、不提交、不进提交门，`review=not_applicable`。

督导或工具将回报写入 `dispatch/<图>/dry-run.md`，记录绑定该版本图纸的 `drawing_hash` 与 `at`，且 `at` 必须早于该图注册时间。未注册图纸经派发、只读执行和接收回报即跑通。复跑 REQ-144 / AC-169/c1–c5，覆盖三轴、豁免、记录绑定、只读与未注册成功路径。

```text
py -m unittest tests.test_worker_contract.DryRun
```

## Teaching · 用教学增量和冷启动证据收口

从 M7 起，每个里程碑收口必须附教学增量与冷启动复跑证据。每条踩坑要对应具体 skill 或文档的原行和修改行，复跑记录写明撞墙次数。M7 以当轮冷启动复跑建立 baseline，后续里程碑与上轮对比。零踩坑时写明「无新增踩坑」并列出复查过的文档行。缺项拒绝收口。

教学债与 P2 债同等处理，每项须有 owner 和到期，收口前清零，不自动降级。本门从 M7 起生效。复跑 REQ-152 / AC-177/c1–c4，覆盖缺材料、行号映射、冷启动基线和债务。

教学材料的 `rerun.record` 必须用仓库根内的相对路径和文件字节 SHA-256 绑定 `codist/run-baseline@2` 记录。记录至少绑定两份路径不同的 `evidence` 文件，其中恰好一份文件名为 `gates.log`（不区分大小写）；收口时重新计算记录及每份证据的 SHA-256。用校验过的日志字节逐行复算本次 `<run_id> | ... | exit=N` 的总调用数与非零调用数，忽略 `ANNOTATION` 和其他运行前缀；本次格式有误或没有调用行都拒绝收口。复算结果必须分别等于记录的 `gate_calls` 和 `gate_nonzero`；材料的 `wall_hits` 必须等于 `gate_nonzero`，`run_id` 也须一致。只填运行标识和计数（即使有 `baseline`）的旧形状拒绝收口。`review.status` 可写 `completed` / `attempted` / `not_run`；缺省 `completed`。`attempted` 表示尝试过但没有有效报告，`not_run` 表示未运行；两者都不等于零缺陷。

```text
py -m unittest tests.test_worker_contract.Teaching
```

### M7 踩坑与复查行

- 红控制探针要写成「未实现就失败」的常红控制，而不是修好后会转绿的行为测试；否则收口会把它当非法红转绿。
- 派工 target 只接受 `DRW-xxxx` / `DRW-xxxx/Txx`；含盘符、反斜杠、点段或空白的路径在入口拒绝。
- 干跑隔离在无 OS 沙箱时只能做到临时副本 + 快照还原；剩余边界记 M8 前置。

### M7B 冲击锥、对齐流与双锚操作口径

- **冲击锥与 `codist/impact@2`（`codist.impact_cone`）**：凡 `(prd_rev, arch_rev)` 新对修改或删除既有 REQ/AC（新增 REQ/AC 不进锥），须经 `{python} -m codist.impact_cone record --prd-rev <P> --arch-rev <A> --level <none|minor|major> --summary <S> --rationale <R> --at <ISO> [--defenses <file>] --write` 生成 `codist/impact@2`（`codist/impact@1` 只读兼容，禁止新建），再以 `{python} -m codist.impact_cone check [--pair <PRD>.rev<P>__<ARCH>.rev<A>]` 校验。判定顺序：先核 `cone.inputs[]` 按 `(kind, id, rev, hash)` 字典序与 `cone.ledger_seq` 对应账本权威清单一致，再按清单钉死快照重算 `cone.sha256`（不符报 `E_IMPACT_CONE_MISMATCH`），最后核 `three_defenses.contract_break` 逐项覆盖 `second_order` 且证据路径存在（漏答报 `E_IMPACT_CONE_UNANSWERED`）。记录后改源码或注册无关新图不改变哈希。
- **对齐流、`kind: "align"` 与 `declarations.retires[]`**：缺失/失效冲击锥记录或 `cone.status != "complete"` 时，常规 `build`/`fix` 在 `drawing_register` / `dispatch_request` 全冻结（`E_ALIGNMENT_REQUIRED`）；`complete` 时仅冻结与待对齐集合相交的目标；收敛动作（`impact_cone record`、`arch register`、`milestones confirm`、`drawing amend --reason align`、`kind: "align"` 派工与评审）永久放行。记录后新建独立 `drawing_id` 可直接认领被改 REQ，但跨图 `ref`/`depends_on` 指向待对齐集合仍拒；锥内图或改动锥覆盖条款的既有图新版本必须走 `drawing amend --reason align`。`kind: "align"` 任务必填非空 `declarations.retires[]`，闭集四谓词：`absent_symbol {path, symbol}`（收口 AST 验删）、`absent_literal {path, literal}`（`literal` 长度 ≥3）、`absent_file {path}`、`additive_only`（纯增量，修改或删除既有条款报 `E_ALIGN_RETIRE_REQUIRED`）。注册期豁免 `align` 目标 AC 可达检查，收口必验目标 AC 实跑通过且所列 `retires[]` 全部成立。
- **老图 `amend` 显式 `legacy_schema` 与在建 `planned` 模块**：老图升顶层 `@7`（`revision >= 2`）时，未改动历史任务可声明 `legacy_schema`（低于顶层且须等于父快照注册版本），去掉该键后与父快照同名任务逐字节一致即按父版规则验；篡改、新增任务或 `rev1` 使用分别报 `E_LEGACY_TASK_MODIFIED` / `E_FIELD_UNKNOWN`。施工期仅 `codist.arch check` CLI 对已登记 `planned` 且在 `target_state` 的落盘模块给 `W_ARCH_PLANNED_MATERIALIZED`（warning，exit 0）；`arch register` 与收口仍按严格门拒绝。
- **双锚例外 `M<N>[A-Z]?@YYYY-MM-DD` 与收口债门**：只适用于原绑 `arch_rev` 的三张 ARCH 侧例外表（`arch/layers-allowlist.json`、`arch/clock-allowlist.json`、`arch/ratchet.json` 行内可选 `due`）；里程碑已收口或注入日期已过任一成立即逾期，新增整数报 `E_DEBT_DUE_BINDS_REV`，锚定在当前收口里程碑的例外拒收口。四张既有日期表（`REVIEW-DEBT`/`P2-DEBT`/`RUN-DEBT`/`PORTABILITY-EXEMPTIONS`）保持 `YYYY-MM-DD` 不改；收口同时由 `closure.py` 拦截 `RUN-DEBT` 畸形/过期，并配合 `codist.review_debt check` 核销评审债。

### M8 评审真值、派工前置与作战卡

- **派工前先过 `codist.next preflight`**：`{python} -m codist.next preflight --prompt-file <派工书> [--json]`
  判四类——目标任务是否 `current_task`、三轴是否与 `recommendation` 一致、回归命令里的 `tests.<module>`
  是否存在、实际写集是否逐字记录且未声明改动有 finding 覆盖（图纸任务看 `declarations.created/modified`，修补单看 `order.json`
  的 `write[]`；声明写集只作影响面/评审对照，不是允许列表。若现行 preflight 仍硬拒未声明写集，按 `docs/TODO.md` 的 M10C 工具债交督导裁决，不得限制 agent 在禁写集内选择最优实现）；不合规退出 2，`dispatch/M8/tools/run_worker.py` 拿到非 0 **不启动**通道。机器头写在
  前 10 行：`<!-- preflight: task=<图纸id/Txx|单号/Fxx> drawing=DRW-#### stage=<stage> write=<逗号分隔> -->`
  （修补单用 `order=` 代替 `drawing=`）。
- **正式评审报告是单文件 `codist/review@2` JSON**：`reviews/**/review.jsonl` 与纯 Markdown 一律拒收；
  `review check <报告> [--blast] [--view]` 是唯一读取面（`--view` 只写 stdout、不落盘），
  `submit.accept_code` 与 `review check` 共用同一条验证链（束内字节重验、当轮快照与作答收据、前报两级绑定）。
  发布不变量：**正式 JSON 可见 ⟺ 整批已提交**，可见之后不回滚；启动时探测同目录硬链接与 `st_nlink`，
  不可用直接 `E_CAPABILITY /publish`，不降级 copy+rename。
- **四张作战卡与 60 行口径**：`worker/{arch,code,management,requirements}.md` 各 ≤60 行，首段必须有
  防带偏安全阀、命令流之前必须有禁止写集红线、命令流是本类型标准四步、实证坑 ≤5 条；
  `{python} -m codist.doctor`（或 `--worker-cards`）判这五类并**定位到文件与行**，`skills/**` 仍按 200/50 判。
  派发前的候选骨架用 `{python} -m codist.scaffold skeleton --drawing <图纸> --out <x.skeleton>`，
  形状从 `codist.drawing` 的权威 schema 派生，只出候选、不判绿、不注册。
- **只读自检与干跑**：`drawing check <候选> --stage list` 是只读自检；`--stage full` **会落
  `drawing.validated` 并写 `drawings/<id>.rev<N>.json`**，只对将要注册的那一版用，别拿它试候选。
  干跑记录按机器结论行（`干跑结论：无缺口` / `有缺口 N`）+ 编号清单 + `## 处置` 表判，
  缺一样即 `E_DRY_RUN_OPEN`。

### M8 冷启动复跑（RUN11）复核结论

- **自评审必须早于 `drawing check --stage full`**：`full` 一过就落 `drawing.validated` 并把该 revision
  锁死（`E_REVISION_REWRITTEN`），此后再自评审发现的图纸问题只能靠升 revision，不能原地改（`full` 不检查自评审，
  前置是操作要求）。RUN11 因此停在
  `STATUS: blocked`：图纸 rev1 已注册，但自评审 r1 判 fail（图纸本体 3 条 P1，与工具无关）。
- **待签提示里的 `by: "operator"` 只是示例**：代签必须先拿到带 `capability_ref` 的操作员授权，并严格只签
  授权范围；RUN11 只签了 `codist_run11` 的 `DRW-0001` rev1，明确拒绝代签 rev2。
- **干跑记录不能由被派 worker 自己写**：RUN11 用预置的 `dispatch/DRW-0001/dry-run.md` 让干跑门空转；
  干跑记录只能由督导或工具在注册前落盘；当前机器只校验本稿哈希、不验作者，**这是要求不是保护**（M9 债 `M9-DRYRUN-SELFWRITE`）。
- **ADR 命名**：ARCH 用两位 `ADR-01…05`、而 `drawing_schema` 按三位 `ADR-\d{3}` 校验时，`slice_digest`
  会报 `E_ARCH_STALE` 假阳性（`fix` 还误导向「ARCH 已升版」）。**ADR 订阅是可选的**：本段实际过门方式是省掉该可选订阅，
  不是改 ARCH 命名（三位 `ADR-xxx` 格式门仍在）；M9 修命名/切片匹配（`M9-ARCH-STALE-ADR`）。

### M9 常驻督导、通道配置与评审执行位置

- **通道配置只有一个来源**：`.codist/agents.json` 的 `worker.code[]` 与 `review[]`，每项写
  `channel`/`provider`/`model`/`effort`/`timeout_s`/`priority`；`priority` 小者先用、失败按序换下一只。
  派工事件与收据里都带 `config_digest`，改配置等于换一轮口径，别只改命令行。
- **codex 与 agy 的启动差异**：`codex` 通道（施工 `gpt-6.2-sol`、评审 `gpt-6.2-astra`）要求项目在 Git 工作树内，
  否则起手就 `Not inside a trusted directory`（临时沙箱先 `git init`，不是放宽门禁）；`agy`（`gemini-4-neon-high`）
  不需要，但整轮不吐增量，进度只能看 `status.json` 与输出文件 mtime。agy 启动自检偶发 `EOF` 是通道瞬断，
  有界重试，不按间隔退避、不据此判通道损坏。
- **评审的执行位置（REQ-182）**：worker 只**触发**评审（收据里的 `review` 字段），评审进程由宿主/督导在 worker
  之外执行；worker 不把「我跑过评审」写进回执，也不自评 pass。
- **独立性按 `(provider, model)` 成对判**：评审与 worker 的通道对相同即 `E_CAPABILITY /reviewer/independence_declared`；
  还要同时具备 `read_only` 证明、`role=reviewer`、以及**受审束里的 worker 通道事实**——束内 gate 输出路径必须解析到
  本次派工的 runner，留着上一轮的 `run/workers/<旧 run_id>/...` 等于没有事实。
- **取消与超时（F-01）**：硬超时/关闭先发信号；可杀路径（生产子进程树）与响应取消的 runner 必须确认退出后才返回终态；
  非协作 in-process runner 在有界宽限后返回，回执如实带 `runner_exited=false` 并写明原因，取消围栏阻断事后发布，不得洗成成功。
- **常驻督导的唤醒面只有 `run/supervisor/wake_packet.json`**：残留旧包会让新督导**立刻**判「已唤醒」停机，
  起督导前先归档删除；`scripts/supervisor_watch.py` 退出即代表收到唤醒（0=有包／1=超时／2=异常），
  必须挂成受管后台任务，**回合内不许阻塞等它**。

### M9 冷启动复核（RUN12B）结论

- **RUN12B 的实测口径**：codex 通道（`gpt-6.2-sol`/high）在沙箱 `codist_run12` 从四事件前缀起跑，
  `run/gates.log` 共 6 调用 / 2 非零，把 `DRW-0001` rev1 送进 `drawings/REGISTRY.json`
  （`drawing_hash = 7ff67788…`，账本 `drawing.validated` seq 5）；首轮 `--stage list` 只剩 3 条
  `W_E2E_COVERS_DECLARED`（0 blocking）。记录见 `dispatch/RUN12B/run.json`。
- **codex 起手要求 Git 工作树**：沙箱不在仓里时 `codex exec` 直接 `Not inside a trusted directory`，
  沙箱 `git init` 之后才起得来；`--sandbox workspace-write` 只放开 `--cd` 指向的目录，外部回执目录
  （`dispatch/…`）写不进去，产物只能先落沙箱 `run/calls/`，再由督导搬入记录目录。
- **自评审没出结论就不算审过**：`codex exec -m gpt-6.2-astra` 首次 app-server 初始化 `os error 5`，
  改沙箱内运行目录后 `invalid peer certificate: UnknownIssuer`（TLS）；本轮 `rerun.review` 记 `not_run`，
  图纸的独立评审债继续挂着，不冒充 pass。
- **改稿会让绑定集体过期**：`E_CONFIRMATION_MISSING` 代签后，同一份稿再改会撞 `E_DRY_RUN_OPEN`
  （`dry-run.md` 的完整 64 位 `drawing_hash:` 行）、`E_PLACEHOLDER_SHAPE`（占位 `artifact.hash`）
  与多条 `E_RESOLUTION_ORDER`（`resolution_by` 顺序必须与入口首次触达序逐项相等）；三处都按 `fix`
  重绑才 `exit=0`，都不是放宽门禁。
- **首轮快照会过期**：`first-round.json` 记的是第一次 `--stage list`（3 条 W）；改稿后的第二次 list 已不同，
  报告必须两次都给，不能拿终态冒充首轮。

### 沙箱里跑门禁的两个坑（2026-11-29 实测，T05 两轮都栽在这）

- **裸 `python` 是 uv 的 3.13，没有 tzdata**：任何 `ZoneInfo("Asia/Shanghai")` 都会崩
  （`zoneinfo._common.ZoneInfoNotFoundError`）。一律 `py -X utf8`。
- **codex 的 `workspace-write` 沙箱只放开 `--cd` 目录**：用例往 `%TEMP%` 写配置会被拒，
  `tests.test_supervisor_budget` 里两条配置用例报 `E_INTERNAL`（agents.json 写不进去），
  但**宿主上同一套件 15/15 全绿（20.9 s）**——这是假红。
  ⚠ **别把临时目录指到仓内**（2026-11-29 傍晚的 `run\tmp` 写法已撤回）：临时工程落在仓内后，
  `agents_config.project_root` 会往上解析到真实仓，而不带 `--timeout-s` 的 `supervisor wait` 是**无限等待**，
  套件会在 `SupervisorCli.test_unknown_subcommand_rejected` 挂死。正确做法是指到**仓外且可写**的目录：

  ```powershell
  $tmp = Join-Path $env:LOCALAPPDATA 'codist-worker-tmp'
  New-Item -ItemType Directory -Force $tmp | Out-Null
  $env:TEMP = $tmp; $env:TMP = $tmp
  ```

  只改环境变量，命令字符串不动（改了会与图纸登记的 `step.run.cmd` 对不上，证据收不上来）。
  沙箱连仓外可写目录都不给时，C-01 由宿主执行并落证据，不许改用例换绿。
- 判据：worker 报的门禁红要先在**宿主**复跑一次；宿主绿、沙箱红 = 环境，不记产品缺陷，
  但要进 M10 的运行期缺陷清单（`docs/M10-BACKLOG.md` D7 / D12）。
