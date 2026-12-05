# M4.2 施工报告（设计链架构门）

> 施工会话（worker）→ 督导。交付基线：`main` @ `eafb6cf`（我的改动由督导提交为 `9340847`）。
> **我在 A2 期间未提交 Git、未写真实账本（交付时 170）、未改已注册产物**
> （`prd/**`、`drawings/**`、`arch/ARCH-0001.md` rev3、`docs/plan.milestones.json` rev9、
> `docs/MILESTONES.draft.md` 字节未动）。
> 结论：**能交**。`arch@3` / `plan-milestones@2` / `impact@1` / `placeholder@1` 四个契约与四个阻塞点已落地，
> 临时副本演练 19 组门禁全 0（副本 170 → 172）。
> codex 只读评审 **6 次调用**，收口轮 **`ACCEPT` / `P0=0 / P1=0`**；此前 5 次调用共 27 条发现全部修完并补了测试。
> **督导复核后已注册**：`arch.registered` rev4（seq171）、`milestones.confirmed` rev10（seq172），
> 真实账本现为 **172**（这 +2 不是我写的，见 §6）；注册后 §6.1 的十条门禁全 0。

## 1. 交付物

| # | 文件 | 行数 | 职责 |
|---|---|---|---|
| 1 | `dispatch/M4/A2/design.md` | 281 | §2A 十项齐全（对照表/契约/码表/门顺序/生效点/通道/存放/矩阵/清单/自举）+ §11 差异 + §12 实现对齐 |
| 2 | `dispatch/M4/A2/ARCH-0001.rev4.md` | 1308 | ARCH rev4 候选（`@3`，77 模块 = rev3 72 + 5，组件不增不减，6 层对象数组，11 点选型，5 行造买，16 个 ADR，11 条现状断言） |
| 3 | `dispatch/M4/A2/MILESTONES.rev10.draft.md` | 213 | plan rev10 候选（`@2` + `arch{ARCH-0001,4,hash}` + `scale_hint` percent 17→6） |
| 4 | `dispatch/M4/A2/codex-task.md` / `codex.md` / `codex-round1.md` | — | 评审任务与两轮结论 |
| 5 | `dispatch/M4/A2/logs/*.txt` | 19 组 | 副本演练的逐条命令 + 退出码 + 关键输出 |
| 6 | `dispatch/M4/A2/tools/*.py` | 4 个 | 可复跑探针（stale / 缺快照拒 / 删投影重建 / 账本计数 / rev3 快照物化 = 5 个） |
| 7 | `src/codist/*.py` | 见 §2 | 5 个新模块 + 15 个改动模块 |
| 8 | `tests/test_*.py` | 16 个新模块 + `tests/design_chain_support.py` | AC-110…125 的 verify 目标 |
| 9 | `arch/impacts/PRD-0001.rev19__ARCH-0001.rev4.json` | 1 | `bootstrap: true` 的成对影响面记录（minor） |
| 10 | `arch/impacts/REVERIFY-DEBT.json` | 1 | 复验债务表（本轮无 major，空表 + 说明） |
| 11 | `reviews/*.placeholder.json`（3 个）+ `reviews/REVIEW-DEBT.json` | 4 | 占位（ARCH rev4 / PRD rev19 校正 / MILESTONES rev10）+ 14 条历史债务 |

`design_chain_support.py` 是测试夹具（不是产品模块），只写临时根。

## 2. 代码清单

**新增**

| 模块 | 行数 | 职责 |
|---|---|---|
| `src/codist/arch_snapshot.py` | 220 | 内容快照（`arch/<id>.rev<n>.md`）、`snapshot{path,sha256}` 校验、`arch/REGISTRY.json` 重建、legacy 区分、孤儿只报不删 |
| `src/codist/arch_impact.py` | 1007 | `impact@1` 记录（成对/最新/缺记录按 major）、确定性 diff 与候选集、`check_hold` 四个阻塞点、四条通道、授权、复验债务、只读 status |
| `src/codist/impact.py` | 178 | CLI：`status` / `diff` / `record` / `check` |
| `src/codist/review_placeholder.py` | 300 | `placeholder@1` 形状、寄存器 helper、固定提示词、`show`/`check`/`wake`（note `kind=review`） |
| `src/codist/review_debt.py` | 240 | `reviews/REVIEW-DEBT.json` 的形状/引用/覆盖三判据 + `list`/`check` |

**改动**（要点）

| 模块 | 改动 |
|---|---|
| `arch_schema.py` | `@3` 必填集；`technology` 11 点；`build_buy` 七键；`confirmation`（代签来源）；`rollback_of`；`@1/@2` 只读 |
| `arch_layers.py` / `arch_model.py` | 层对象数组（role/definition/depends_on/rejects）；模块只按声明集合判；常量只作 legacy 兜底 |
| `arch_register.py` | 快照 → 事件；幂等重放不重写快照；占位门；`rebuild_file` |
| `arch.py` | CLI 加 `--placeholder/--no-placeholder`、rebuild 接线、findings 带 fix |
| `milestones.py` | 草案 `@2`（`arch` + `scale_hint`）；`check_scale/derive_count`；`arch_gate`（注册/签字/hash 最新/hold/占位）；确认在写者锁内判 |
| `drawing_arch_pin.py` | stale 三条件（`stale_between`）；层集合读声明；`check_impact_gate`（hold + 占位 + 复验债务）；已注册重放不过注册门；hold 用当前对 |
| `drawing_checks.py` | `run_checks` 接 `check_impact_gate` |
| `dispatch.py` | 派工请求阻塞点（target 解析 `DRW-xxxx[/Txx]`、`Txx` fail-closed） |
| `closure.py` | 里程碑收口阻塞点（证据收集之前判） |
| `prd_revision.py` | 只读扫描的 stale 在生效点之后复用 `stale_between` |
| `prd.py` | PRD 注册的占位门（生效点之后） |
| `ledger_core.py` | `arch.registered`（含 snapshot / @3 必带 snapshot / confirmation / rollback_of）与 `milestones.confirmed`（含 arch / scale_hint）的形状校验；旧事件按必填子集兼容 |
| `note.py` | `KINDS` 加 `review` |
| `drawing_codes.py` + `docs/DRAWING-CODES.md` | 39 个新码（§8.19）+ 码表文档同步；`stale`/层口径的正文更新 |
| `docs/capability-baseline.json` + `tests/test_code_capability_trace.py` | 能力清单 238 → 316（新码 + 新 CLI），冻结摘要更新 |

## 3. 契约与码表

与 `design.md` §2 / §3 一致（四个契约逐字段、39 个新码各带 fix 与锁它的测试）。差别只在 §11 记录的五处，
以及施工中定下的四处细节（`design.md` §12）：`milestones check` 保持纯函数、已注册重放不过注册门、
`prd_revision scan` 的 stale 在生效点之后复用同一判据、`impact status` 在生效点之前只说"还没生效"。

## 4. AC-110…125 的实跑结果

```
$ py -3 -m unittest discover -s tests -t .
Ran 2018 tests in 174.225s
OK
```

（HEAD 基线 1809；本轮 +209。命令与退出码：`exit 0`。）

| AC | verify 目标 | 本轮新增/改动 |
|---|---|---|
| AC-110 | `tests.test_milestone_arch_gate` | 新增 12 例（未注册/hash/stale/未签/代签无源/hold/`@1` 只 check/接线/变异） |
| AC-111 | `tests.test_arch_selection` | 新增 12 例（缺项/na 无理由/na:false/未知点/重复点/注册链/变异） |
| AC-112 | `tests.test_arch_build_buy` | 新增 9 例（七键逐个缺、options 空、license 空、未知键、注册链、变异） |
| AC-113 | `tests.test_arch_layers_declared` | 新增 9 例（未声明层、扩展层、缺 rejects/definition、role 覆盖、@2 兼容、变异） |
| AC-114 | `tests.test_arch_confirmation` | 新增 10 例（未签/非法 by/代签无源/时区/未知键/不进 hash/注册链/变异） |
| AC-115 | `tests.test_arch_rollback` | 新增 9 例（形状、进 hash、复用事件类型、仍要签字、新 revision、同内容不 stale、内容变了报 stale、变异） |
| AC-116 | `tests.test_arch_snapshot` | 新增 11 例（整份正文快照、重建、缺快照拒、篡改拒、内容不是注册内容、legacy、孤儿、dry-run、@3 缺 snapshot、变异） |
| AC-117 | `tests.test_arch_impact` | 新增 18 例（形状/等级/成对/排序/最新/重复 revision/非法 revision/坏文件/缺记录 major/bootstrap 边界/变异） |
| AC-118 | `tests.test_arch_impact_diff` | 新增 15 例（确定性、增删换层、受影响图、加宽/删减、篡改、缺内容即拒、变异） |
| AC-119 | `tests.test_arch_impact_gate` | 新增 10 例（三档 × 四点、已完工豁免/重开恢复、缺记录、legacy、复验债务、升版旧 pin、重放、变异） |
| AC-120 | `tests.test_arch_unblock` | 新增 13 例（四条通道、回滚内容核验、授权只放行自身、过期、无时钟、越权、变异） |
| AC-121 | `tests.test_milestone_scale` | 新增 14 例（推导、X% 不是硬指标、缺依据、不一致、变异） |
| AC-122 | `tests.test_review_placeholder` | 新增 14 例（形状、固定提示词、二者之一、陈旧评审、CLI、wake、变异） |
| AC-123 | `tests.test_review_debt` | 新增 11 例（真实清单自洽、覆盖、未知、形状、历史 revision、变异） |
| AC-124 | `tests.test_arch_schema_versions` | 新增 16 例（四个版本、只读兼容、真实 rev3、payload 新旧兼容、事件闭集不变） |
| AC-125 | `tests.test_impact_matrix` | 新增 10 例（3×4×2 矩阵、PRD/ARCH 不在阻塞点、码表投影、接线、变异汇总） |

## 5. 临时副本演练（`%TEMP%`，真实仓库不动）

命令（`dispatch/M4/A2/logs/` 里逐条含 `[cmd]` / `[exit]` / 关键输出）：

| 日志 | 命令 | exit |
|---|---|---|
| `01` | `arch check arch/ARCH-0001.md`（rev4 候选） | 0 |
| `02` | `arch register arch/ARCH-0001.md` → `ARCH-0001 rev4 hash=14a5004f… seq=171` | 0 |
| `03` | `arch check arch/ARCH-0001.md`（注册后） | 0 |
| `04` | `arch rebuild` → `2 个 revision，0 个孤儿快照` | 0 |
| `05` | `milestones confirm docs/MILESTONES.draft.md` → `plan rev10 seq=172` | 0 |
| `06` | `milestones check` | 0 |
| `07` | `plan --check` | 0 |
| `08` | `prd_revision scan` | 0 |
| `09` | `claims check --strict` | 0 |
| `10` | `sources check` | 0 |
| `11` | `sources check --prd prd/PRD-0001.md` | 0 |
| `12` | `ledger verify --full` | 0 |
| `13` | `impact status` → `等级 minor（自举，不参与阻塞）hold=False` | 0 |
| `14` | `review_debt check` | 0 |
| `15` | 12 张图 `drawing check --stage list` | 12 × 0 |
| `16` | `tools/probe_stale.py` → `pin rev3 + 引用 rev4 新增模块 → ['E_ARCH_STALE']`；`未受影响模块 → []` | 0 |
| `17` | 删投影后 `arch rebuild` → 重建成功且含 rev4 快照 | 0 |
| `18` | 移走快照后 `arch rebuild` → `E_ARCH_SNAPSHOT_MISSING`，恢复后成功 | 0 |
| `19` | `tools/ledger_counts.py` → 副本 **172** 条；`arch.registered rev4` 1 条（seq=171）；`milestones.confirmed rev10` 1 条（seq=172）；`plan schema codist/plan-milestones@2` | 0 |

**新图钉旧版**：`16` 用合成 pin 块证明「引用 rev4 新增模块 → `E_ARCH_STALE`」与
「只引用未受影响模块 → 不报」；单测 `test_arch_impact_gate::UpgradedDrawingTest` 另证
「升版沿用旧 pin 同时命中 `E_ARCH_STALE` 与 `E_IMPACT_HOLD`」。没有整张图的返工：
12 张存量图在临时副本里全部 `--stage list` 0。

## 6. 真实账本：交付时 170，督导注册后 172（+2 不是我写的）

```
# 交付时（A2 全程核对）
$ (Get-Content ledger/current.jsonl | Measure-Object -Line).Lines
170

# 督导复核后（2026-11-06T02:55，commit 9340847）
171  arch.registered       ARCH-0001 rev4   arch_hash=14a5004f…
172  milestones.confirmed  rev10            payload 带 arch + scale_hint
$ (Get-Content ledger/current.jsonl | Measure-Object -Line).Lines
172
```

交付时的 `git status`（供对账；这之后督导已把 A2 的改动提交为 `9340847`）：

```
 M docs/DRAWING-CODES.md              ← 本轮
 M docs/capability-baseline.json      ← 本轮
 M reviews/PRD-0001.rev19.placeholder.json  ← 本轮（校正到 placeholder@1）
 M src/codist/*.py (15 个)            ← 本轮
 M tests/*.py (9 个)                  ← 本轮
?? arch/ARCH-0001.rev3.md             ← 本轮（物化 rev3 快照，内容 hash 对账本 rev3 事件）
?? arch/impacts/                      ← 本轮（影响面记录 + 复验债务表）
?? dispatch/M4/A2/                    ← 本轮（另含督导的 verify/rehearse.py）
?? reviews/ARCH-0001.rev4.placeholder.json   ← 本轮
?? reviews/MILESTONES.rev10.placeholder.json ← 本轮
?? reviews/REVIEW-DEBT.json          ← 本轮
?? src/codist/{arch_impact,arch_snapshot,impact,review_debt,review_placeholder}.py ← 本轮
?? tests/*.py (17 个)                 ← 本轮（16 个 AC 模块 + design_chain_support）
```

受保护文件：交付时 `git diff --stat prd/ drawings/ arch/ARCH-0001.md docs/plan.milestones.json
docs/MILESTONES.draft.md tests/fixtures/` → **空**；`closure check` **未跑**（避免写脏一次性夹具）。
注册后 `arch/ARCH-0001.md` 与 `docs/plan.milestones.json` 由**督导**提升为 rev4 / rev10（`9340847`）。

外来改动（**不是本轮**）：`dispatch/M4/dispatch.md` 的 +11 行、`dispatch/M4/ROADMAP.md`、
`dispatch/M4/operator-auth.md`、`dispatch/M4/A2/verify/rehearse.py`、`dispatch/M4/{A3,A4,A5}/`、
`dispatch/DRW-0014/`、`tests/test_artifact_review.py`。本轮对外的授权引用只有一个：
`operator@2026-11-05T23:52+08:00:authorize-M4.2#arch-rev4`。

### 6.1 注册后的对账（只读，2026-11-06T03:2x）

| 命令 | exit | 关键输出 |
|---|---|---|
| `codist.arch check arch/ARCH-0001.md`（真实正文 = rev4） | 0 | — |
| `codist.milestones check` | 0 | — |
| `codist.plan --check` | 0 | `PROGRESS.md 与派生结果一致` |
| `codist.prd_revision scan` | 0 | `pass` |
| `codist.claims check --strict` | 0 | — |
| `codist.sources check` / `--prd prd/PRD-0001.md` | 0 / 0 | `全部章节都有判定` |
| `codist.ledger verify --full`（**172** 条） | 0 | — |
| `codist.impact status` | 0 | 生效点 seq=171；`(PRD-0001.rev19 × ARCH-0001.rev4)` 判 `minor`（自举，不参与阻塞） |
| `codist.review_debt check` | 0 | 14 条，未清 14 条 |
| 12 张图 `codist.drawing check --stage list` | 12 × 0 | 含 6 张 `@6` 旧图（生效点豁免） |

全量测试：交付收据 **2018 tests OK**；现在工作树里有 A4 的并发新增（`tests/test_artifact_review.py` 等），
当前 `discover` 是 2031 OK —— **那不是 A2 的数字**，A2 的收据是 `9340847` 时的 2018。

## 7. codex 轮次

> 编号说明：下表按**调用次数**编号。督导工单里说的"第 2 轮"= 本表"调用 2"（返回于 01:24，
> 我写 DONE 之后才到，已据此重开并全部修完）；它之后又跑了调用 3–5。收口轮 = 调用 6。

| 调用 | P0 | P1 | P2 | 处置 |
|---|---|---|---|---|
| 1 | 6 | 5 | 0 | 11 条全部修完并补测试（§7.1） |
| 2 | 5 | 2 | 3 | 8 条全部修完并补测试（§7.2）—— 即督导点名的 5 P0 / 1 P1 / 2 P2 |
| 3 | 3 | 1 | 1 | 5 条全部修完并补测试（§7.3） |
| 4 | 1 | 0 | 1 | 2 条修完（四个阻塞点改读**验证过**的事件；`_drawing_modules` 统一 fail-closed 口径）（§7.4） |
| 5 | 0 | 0 | 1 | 唯一 P2 按"记账 + owner + 到期"处置（§7.5） |
| **6（收口）** | **0** | **0** | 1 | **`ACCEPT`**：复评调用 2 的 6 条全部闭合；唯一 P2 同上，记账处置（§7.6） |

### 7.1 第 1 次调用逐条处置

| # | codex 结论 | 处置 | 落点 |
|---|---|---|---|
| P0-1 | 升版沿用旧 pin 绕过 major | 生效点只认精确命中；hold 用当前对 | `drawing_arch_pin._registered_before_latest_arch` / `check_impact_gate`；`UpgradedDrawingTest` |
| P0-2 | 派工缺影响面上下文 | target 解析三种写法；`Txx` 无法定位图 → minor 下挡住 | `dispatch._dispatch_target`；`check_hold` 的 minor 分支 |
| P0-3 | 非法 revision 让旧记录生效 | 非法 revision / 坏文件都算污染 → major | `latest_record` / `load_records_with_problems` / `level_state` |
| P0-4 | 缺内容证据时伪造 diff | 缺正文即拒；物化 rev3 快照让 diff 永远可复核 | `verify_content`；`tools/materialize_rev3_snapshot.py`；`arch/ARCH-0001.rev3.md` |
| P0-5 | `@3` 缺 snapshot 被当 legacy | `@3` 必须带 snapshot（重建与 payload 校验两处） | `arch_snapshot.registry_document` / `ledger_core._validate_arch_payload` |
| P0-6 | 授权扩成整张图 | 给了 task 只认这一个任务 | `grant_allows` |
| P1-1 | 重复注册破坏快照 | 先查重，`already` 不写快照 | `arch_register.register_file` |
| P1-2 | 入口无时钟 → 授权抛异常 | 无时钟 → 授权不可用 + findings；派工传 requested.at | `active_grants` / `dispatch.once` |
| P1-3 | PRD 回滚没落实 | `verify_revert`（内容 key 比较）+ 矛盾判据 | `arch_impact.verify_revert` |
| P1-4 | 升版后历史债务被判未知 | 债务清单也认账本里的历史 revision | `review_debt.known_artifacts` |
| P1-5 | 变异/接线测试不足 | 补 4 处：回滚变异、里程碑码断言、派工/图纸/收口接线 | 见 §7.1 各行测试名 |

### 7.2 第 2 次调用逐条处置（督导点名的 5 P0 / 1 P1）

| # | codex 结论 | 处置 | 落点 |
|---|---|---|---|
| P0-1 | 派工 minor 的模块影响被绕过 | 读目标图的模块集合传给 `check_hold(modules=…)` | `dispatch._drawing_modules` / `impact_gate` |
| P0-2 | 账本读失败 fail-open | 派工抛 `DispatchError("io")`；收口转带码 findings 退 2 | `dispatch.impact_gate` / `closure._impact_hold_findings` |
| P0-3 | `_previous_revision` 不看账本 | 前版 revision 以账本为准；正文缺失/核不上一律 `E_IMPACT_EVIDENCE` | `_previous_registered` / `verify_content(…, events)` |
| P0-4 | 同 `(arch_id, rev)` 改内容仍可注册 | 新增 `E_ARCH_REVISION_REWRITTEN`，拒绝在写快照/追加事件之前 | `arch_register.register_file` |
| P0-5 | 物化快照没有 hash 绑定 | `compute_diff(events=…)` 核两侧内容 hash；`rebuild` 核 legacy 物化正文 | `arch_impact.compute_diff` / `arch_snapshot.registry_document` |
| P1-1 | 回滚没核注册关系 | `revert_of` 必须是已注册 revision；记录要绑最新 PRD | `verify_revert` |
| P1-2 | 接线测试只测 major | 补 minor + 模块级接线用例 | `WiringTest` |
| P2 | 缺失的对抗用例 | 补 6 条（见下表） | 见下表 |

P2 要求的 6 条对抗 → 实际测试名（全部走真实入口，`tests/` 里可逐个跑）：

| 对抗 | 测试 |
|---|---|
| 损坏账本时派工拒绝 | `test_impact_matrix.py::WiringTest::test_broken_ledger_refuses_dispatch`、`::test_tampered_ledger_cannot_erase_the_adoption_point` |
| 损坏账本时收口拒绝（真实入口） | `test_impact_matrix.py::WiringTest::test_broken_ledger_refuses_milestone_close_entry` |
| 同 revision 不同 hash 拒绝 | `test_arch_register.py::RegisterTest::test_same_revision_with_a_different_hash_is_refused` |
| 已注册旧 revision 缺正文 → `E_IMPACT_EVIDENCE` | `test_arch_impact_diff.py::ContentRecheckTest::test_registered_history_without_body_is_refused` |
| 无事件引用的物化正文被篡改 → 拒 | `test_arch_impact_diff.py::ContentRecheckTest::test_tampered_legacy_body_makes_the_diff_unverifiable`、`test_arch_snapshot.py::SnapshotTest::test_tampered_legacy_body_is_refused`、`::test_empty_legacy_body_is_refused` |
| 回滚指向未注册 revision → 拒 | `test_arch_unblock.py::ChannelTest::test_revert_of_an_unregistered_revision_is_refused` |
| 真实派工 `minor + affected.modules` 不漏挡 | `test_impact_matrix.py::WiringTest::test_dispatch_minor_blocks_on_the_drawing_modules`、`::test_dispatch_refuses_a_malformed_module_declaration` |

### 7.3 第 3 次调用逐条处置

| # | codex 结论 | 处置 | 落点 |
|---|---|---|---|
| P0-1 | 图纸 `modules` 声明畸形时 minor 放行 | `modules=None`（无法确认）→ minor 下挡住；只有明确空数组才算"没有模块" | `dispatch._drawing_modules` / `check_hold` |
| P0-2 | 伪回滚能解除 hold | `verify_revert` 六步：注册关系 → 记录绑最新 PRD → 两侧 revision → 两侧注册 hash → 语义内容 → 等级矛盾 | `arch_impact.verify_revert` |
| P0-3 | schema 损坏的记录被静默丢弃 | 解析失败/非对象/schema 不认识 → `E_IMPACT_SHAPE` 污染 → major | `load_records_with_problems` |
| P1-1 | 空的 legacy 物化正文跳过核验 | 文件存在就必须核验；空文件 → `E_ARCH_SNAPSHOT_HASH` | `arch_snapshot.registry_document` |
| P2-1 | 部分测试没验证声称的分支 | 坏账本收口走真实 `closure.confirm`；派工 `once` 断言具体异常；补"非最新 PRD""内容不同"两条定向用例 | `test_impact_matrix` / `test_arch_unblock` |

### 7.4 第 4 次调用逐条处置

| # | codex 结论 | 处置 | 落点 |
|---|---|---|---|
| P0 | 只验 seq 的读取面会被"改一个 payload 字节"骗过：篡改 `arch.registered.payload.schema` 抹掉生效点 → 影响面门放行派工 | 四个阻塞点 + 只读状态 + `prd._review_gate` + `impact` CLI + `arch_register`（同版本查重 / rebuild）+ `dispatch._find_pair` 全部改读 `Ledger.verified_events()`（验链 + 验 payload）；失败一律 fail-closed | `dispatch.impact_gate` / `closure._impact_hold_findings` / `milestones` confirm / `arch_impact.check_hold`/`status` / `prd._review_gate` / `arch_register` / `dispatch._find_pair`；新测试 `WiringTest::test_tampered_ledger_cannot_erase_the_adoption_point` |
| P2 | `drawing_arch_pin._drawing_modules` 把非法 `modules` 折成空集 | 与派工侧同口径：缺失/非数组/条目缺 id → `None`（无法确认） | `drawing_arch_pin._drawing_modules` / `_stale_applies` |

### 7.5 第 5 次调用

`P0=0 / P1=0`（当次）。唯一 P2 是「`_stale_applies` 把"模块集合未知"折成空集，
只读 `prd_revision scan` 可能漏报 `E_ARCH_STALE`」——按 P2 处置规则记
**owner=supervisor / 到期=M5**，理由与证据：

- 注册主路径先过 `drawing_schema` 的 `architecture.modules` 必填与结构短路
  （`src/codist/drawing_schema.py` 的 `ARCH_REQUIRED`、`drawing.py:688-691`），畸形块到不了影响面门；
- 残留只在**只读诊断**（`prd_revision scan`），不产生错误状态、不放行任何注册或派工；
- 与它同源的派工侧已 fail-closed（`modules=None` 在 minor 下挡住，见 §7.3 P0-1），
  图纸侧一旦结构门放宽要同步收紧——这条已写进 §8 风险清单。

### 7.6 第 6 次调用（收口）—— `ACCEPT`

督导复核时指出：**第 2 次调用（返回于 01:24）我是在写完 DONE 之后才读到的**，因此"delivered"
当时不成立——已把 `DONE.md` 改成 `in-progress`，把该轮 6 条逐条重开并给出闭合证据（`DONE.md` §2），
然后跑了收口轮（`codex-task.md` 复评这 6 条 + 全量对抗）。

**收口轮结果（`codex.md` 原文，2026-11-06T03:12）：**

```
结论：按判据 **ACCEPT**。6 条修复均已闭合；唯一残留为只读扫描口径的 P2。
### P0
无。
### P1
无。
P0=0 P1=0 P2=1
```

**唯一 P2**（与第 5 次同一条，codex 明确"不构成放行缺陷"）：图纸 `architecture.modules` 声明畸形时，
只读 `prd_revision scan` 可能漏报 `E_ARCH_STALE`（`_drawing_modules()` 返回 `None` 后被 `or ()` 折成空集）。
处置：**记账 + owner=supervisor + 到期=M5**——注册/升版主路径先过 `drawing_schema` 的结构门
（`ARCH_REQUIRED` 含 `modules`，结构错短路），畸形块到不了影响面门；派工侧已 fail-closed。
若要现在收掉：在 `_stale_applies` 里把"`modules is None` 且 `affected.modules` 非空"判成 stale 即可（1 行）。

历史轮存档：`codex-round1.md` … `codex-round6.md`；`codex.md` 是最近一轮（收口轮）。

## 8. 未完成 / 风险 / 给督导的注册步骤

**未完成（明确顺延）**

- 夹具隔离（A3）：本轮不跑 `closure check`，`tests/fixtures/{close-cycle,amend-cycle,scope-change}` 未动。
- `#39` 的通用「machine run 必须断言内容」判据（A3）：本轮每个新门只做「抽掉判据 → 码消失」的变异测试。
- 评审机器化（M5）：`review.jsonl`/17 码/p0–p3/accepted 未做；占位只到「可枚举 + 唤醒当前会话」。
- 图纸/收口两个阻塞点没有 `--now` 入口：存在未过期授权时它们把授权按**不可用**处理（fail-closed，
  需要授权时由督导在带时钟的入口跑，或给这两个命令加 `--now`）。

**风险**

- `arch/ARCH-0001.rev3.md` 是**物化**的历史快照（没有事件引用，内容 hash 等于 rev3 事件的 `arch_hash`，
  写前由 `tools/materialize_rev3_snapshot.py` 核对）。它让 `impact@1` 的 rev3→rev4 diff 可复核；
  若督导认为"快照只能由注册写出"，删掉它会让 rev4 删/换层之外的候选集在注册前不可复核
  （`arch rebuild` 不会把它当孤儿，因为 rev3 已注册）。
- 占位 `reviews/MILESTONES.rev10.placeholder.json` 绑的是**计划内容 hash**：督导若在确认前改动
  `MILESTONES.draft.md` 的里程碑结构（不是措辞），要重新 `make_placeholder`，否则 `confirm` 会报
  `E_PLACEHOLDER_MISSING`。命令见 §8 步骤 4。
- 能力基线从 238 涨到 316（39 个码 + 39 个 CLI 能力），冻结摘要已更新；这是 AC-82 棘轮的正常追加。

**给督导的注册步骤（精确命令，逐条可复跑）**

```powershell
cd F:\codist
$env:PYTHONPATH = (Resolve-Path .).Path + '\src'
# 1) 候选提升为正式文件（覆盖前先看 diff）
git --no-pager diff --no-index arch/ARCH-0001.md dispatch/M4/A2/ARCH-0001.rev4.md | Select-Object -First 40
Copy-Item dispatch/M4/A2/ARCH-0001.rev4.md arch/ARCH-0001.md -Force
Copy-Item dispatch/M4/A2/MILESTONES.rev10.draft.md docs/MILESTONES.draft.md -Force
# 2) 注册 ARCH rev4（写快照 + arch.registered，+1 事件）
py -3 -m codist.arch check arch/ARCH-0001.md          # 期望 0
py -3 -m codist.arch register arch/ARCH-0001.md        # 期望 seq=171
py -3 -m codist.arch rebuild                           # 期望 0，2 个 revision
# 3) 确认 plan rev10（+1 事件）
py -3 -m codist.milestones confirm docs/MILESTONES.draft.md   # 期望 seq=172
# 4) 若第 3 步报 E_PLACEHOLDER_MISSING（草案结构改过）：
py -3 -m codist.review_placeholder check reviews/MILESTONES.rev10.placeholder.json
py -3 -c "import sys; sys.path.insert(0,'src'); from codist import review_placeholder as r, milestones; from codist.canonical import content_hash; from codist.ledger_store import Ledger; b,_=milestones.parse_document(open('docs/MILESTONES.draft.md',encoding='utf-8').read()); rev=milestones.next_rev(Ledger('.').events()); d=content_hash(milestones.plan_document(b)); r.write_placeholder('.', r.make_placeholder('milestones','MILESTONES',rev,d,reason='rev10 计划内容变更后重新落占位',target_milestone='M4',created_by='supervisor',at='2026-11-06T00:30:00+08:00'))"
# 5) 全门禁
py -3 -m unittest discover -s tests -t .
py -3 -m codist.arch check arch/ARCH-0001.md
py -3 -m codist.milestones check
py -3 -m codist.plan --check
py -3 -m codist.prd_revision scan
py -3 -m codist.claims check --strict
py -3 -m codist.sources check
py -3 -m codist.sources check --prd prd/PRD-0001.md
py -3 -m codist.ledger verify --full
py -3 -m codist.impact status                           # 期望 minor（自举，不参与阻塞）
py -3 -m codist.review_debt check
foreach ($d in (Get-ChildItem drawings/DRW-*.md)) { py -3 -m codist.drawing check $d.FullName --stage list }
# 6) 账本必须是 172（170 + arch.registered rev4 + milestones.confirmed rev10）
(Get-Content ledger/current.jsonl | Measure-Object -Line).Lines
```

## 9. 明确声明

**我在 A2 期间未提交 Git、未写真实账本（交付时仍 170）、未改已注册产物**（`prd/**`、`drawings/**`、
`arch/ARCH-0001.md`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`）；未碰三组一次性夹具；
未跑 `closure check`；未新增事件类型（`EVENT_TYPES` 仍 36）；占位只回当前会话（不新增 DSH 发送）。

**账本 172 的 +2 是督导复核后的注册**（`9340847`：`arch.registered` rev4 seq171、
`milestones.confirmed` rev10 seq172），与我副本演练里的 seq 完全一致；不是本会话写的。
