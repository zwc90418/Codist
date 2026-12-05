# DRW-0014 M4 设计链架构门与评审占位

> 本稿是 `DRW-0014` **rev2**（`codist/drawing@7`，M4，PRD-0001 **rev33**，ARCH-0001 **rev19**）。
> 只覆盖 REQ-72、REQ-91…101 与 AC-91、AC-110…125。注册由督导做；本文件是工作稿，
> `confirmation` 由督导代签。
>
> **本图是 M4.2 已交付实现的追溯合同；任务以 baseline 复核，收据由 A5 生成。**
> A2 已经交付了 `src/codist/**` 与 16 个 AC 测试模块；本图不把那些文件声称为本轮
> `created`，只在 `declarations.materialized` 里如实登记“A2 已交付，本任务以 baseline 复核”。
> 本图真正新建的只有 `tests/test_artifact_review.py`（AC-91 的 verify 目标，A2 缺失）与
> `dispatch/DRW-0014/T0x/receipt.md`（A5 生成）。

## 1 边界与待办对照

| 项 | 本图处置 |
|---|---|
| REQ-91 里程碑确认必须引用已注册且已签字的 ARCH | T03（`milestones.arch_gate`） |
| REQ-92 ARCH 技术选型 11 个设计点 | T02（`arch_schema.check_technology`） |
| REQ-93 造/买与开源复用七键 | T02（`arch_schema.check_build_buy`） |
| REQ-94 层集合由项目声明 | T02（`arch_layers.check` / `arch_model.check`） |
| REQ-95 ARCH 签字与代签来源 | T01（`arch_schema.check_confirmation`） |
| REQ-96 内容快照、回滚、内容 hash 判 stale | T01（`arch_snapshot` / `arch rollback`） |
| REQ-97 影响面记录、成对、确定性 diff | T04（`arch_impact` / `impact`） |
| REQ-98 三档处置、四个阻塞点、四条通道、复验债务 | T05（`arch_impact.check_hold` 在四个调用点接线） |
| REQ-99 里程碑双输入与规模提示 | T03（`milestones.check_scale`） |
| REQ-100 评审占位与历史债务 | T06（`review_placeholder` / `review_debt`） |
| REQ-101 契约版本化、码+fix+变异、矩阵 | T07（`arch@3`/`plan-milestones@2`/`impact@1`/`placeholder@1`；三档×四通道×两个 hold 制品 + PRD/ARCH 注册入口复跑） |
| REQ-72 制品评审 | T06（AC-91 的评审证据覆盖与四个注册门） |
| 自动生成架构 / 好坏判定 / 评审机器化（17 码、accepted） | **不做**：归 M5；本图只做到可枚举占位与债务 |
| 新事件类型 / 改 PRD / 改 ARCH rev19 | **不做**：回滚复用 `arch.registered`；本图只 pin 已注册 rev19 |

本图 8 个任务里 T01–T05、T07 是 `baseline`（A2 已交付行为的复核），T06 是 `build`
（本轮唯一新建测试 `tests/test_artifact_review.py` 补 AC-91），T08 是 `integration`
（17 条目标模块复跑 + PRD 一致性）。17 条 AC 逐条落在 `traces.ac_refs`，
没有一条靠“其他测试顺带”。rev2 的步骤总数 **44**（rev1 的 42 步 + T08 的 C-16/C-17
两条新入口接线走查），wiring **41**（37 − 2 条方向修正 + 4 条新增），入口 **15**（13 + EP-14/EP-15）。

## 2 声明诚实性（本轮最容易翻车的地方）

- **A2 已交付的源码与测试**：一律 `declarations.materialized`，理由写“A2 已交付，本任务以
  baseline 复核”。`created` 只用于本图/A5 真正新建的 8 份 `dispatch/DRW-0014/T0x/receipt.md`
  与 `tests/test_artifact_review.py`。
- **baseline 任务的 `must_not`** 都含“不得改实现”，且交付物不含 `kind: command`
  （`E_BASELINE_MUST_NOT`）。
- **`done_when.evidence`** 列的是本任务每条 `steps[].run.id`（`C-xx`），machine 断言逐条绑到
  这些 run；`X-xx` 是断言编号，不是 run 编号，所以 evidence 不列 `X-xx`（校验器要求
  evidence 覆盖 machine 断言的 run）。
- **`drawing_arch_pin.py`**：T05 的真实交付物，但 **ARCH rev19 的 `modules[]` 仍没有登记它**
  （ARCH 只增不删，本轮不能改 ARCH）。因此它**不**出现在 `architecture.modules[]`
  ——否则会报 `E_ARCH_MODULE_UNKNOWN`。T05 的 D-02 用 `infrastructure{owner:T05}` 登记归宿，
  不伪造模块归属；这是一条 ARCH 缺口，报告里如实登记。
- **`ledger#main` 已移交给 T07**：T08 是集成/离线复跑，不实现 ledger。T07 的 D-02 交付
  `src/codist/ledger_core.py`，并声明 `ledger#main`；`DRW-0001` 的 T01 与 `DRW-0014` 的
  双属主因此解除。T08 的 `authority_of` 只保留它在集成轮真正消费的符号。
- **EP-14 直接接 `dispatch.once`，不新声明 `flow` 模块**：`flow` 已由已注册的
  DRW-0011/T03 持有；本图只在入口/接线里消费 `flow dispatch` 命令，避免再造一个跨图模块属主。

### 2.1 模块 ↔ ARCH rev19 组件/层（逐条对账）

`drawing@7` 的 `architecture.modules[]` 只允许 `{id,layer,path_prefix,responsibility,change_reason}`
（没有 `component` 字段，见 `drawing_schema._SPECS["modules"]`）。组件归属按 ARCH rev19 逐条对账：

| 模块 | ARCH 组件 | ARCH 层 | path_prefix |
|---|---|---|---|
| `arch_schema` | spec-arch | domain | `src/codist/arch_schema.py` |
| `arch_model` | spec-arch | domain | `src/codist/arch_model.py` |
| `arch_layers` | spec-arch | domain | `src/codist/arch_layers.py` |
| `arch_snapshot` | spec-arch | io | `src/codist/arch_snapshot.py` |
| `arch` | gates | cli | `src/codist/arch.py` |
| `milestones` | gates | service | `src/codist/milestones.py` |
| `plan_model` | plan | domain | `src/codist/plan_model.py` |
| `plan` | plan | cli | `src/codist/plan.py` |
| `arch_impact` | spec-arch | service | `src/codist/arch_impact.py` |
| `impact` | gates | cli | `src/codist/impact.py` |
| `dispatch` | dispatch | service | `src/codist/dispatch.py` |
| `closure` | closure | service | `src/codist/closure.py` |
| `review_placeholder` | review | service | `src/codist/review_placeholder.py` |
| `review_debt` | review | service | `src/codist/review_debt.py` |
| `prd` | gates | cli | `src/codist/prd.py` |
| `ledger_core` | ledger | domain | `src/codist/ledger_core.py` |
| `drawing_codes` | spec-drawing | domain | `src/codist/drawing_codes.py` |
| `prd_revision` | spec-prd | service | `src/codist/prd_revision.py` |
| `claims` | spec-sources | cli | `src/codist/claims.py` |
| `sources` | spec-sources | cli | `src/codist/sources.py` |
| `ledger` | ledger | cli | `src/codist/ledger.py` |
| `drawing` | gates | cli | `src/codist/drawing.py` |

除 `drawing_arch_pin`（不在 ARCH rev19 的 `modules[]`，见上）外，其余 22 个模块 id 与层
都能在 `arch/ARCH-0001.md` 的声明集合里找到。`architecture.layers[]` 按 ARCH rev19 的
六层对齐：domain→[]、service→[domain]、io→[domain]、cli→[service,domain,io]、
adapter→[io,domain]、agent→[cli,service]。

## 3 AC 覆盖表（17 条，逐条真实认领）

| AC | 任务 | verify 目标（本图 step） |
|---|---|---|
| AC-91 | T06 | C-01 `unittest tests.test_artifact_review`（本轮新建） |
| AC-110 | T03 | C-01 `unittest tests.test_milestone_arch_gate` |
| AC-111 | T02 | C-01 `unittest tests.test_arch_selection` |
| AC-112 | T02 | C-02 `unittest tests.test_arch_build_buy` |
| AC-113 | T02 | C-03 `unittest tests.test_arch_layers_declared` |
| AC-114 | T01 | C-01 `unittest tests.test_arch_confirmation` |
| AC-115 | T01 | C-02 `unittest tests.test_arch_rollback`；影响面缺失另由 T05/C-03 的影响面门判 |
| AC-116 | T01 | C-03 `unittest tests.test_arch_snapshot` |
| AC-117 | T04 | C-01 `unittest tests.test_arch_impact` |
| AC-118 | T04 | C-02 `unittest tests.test_arch_impact_diff` |
| AC-119 | T05 | C-01 `unittest tests.test_arch_impact_gate` |
| AC-120 | T05 | C-02 `unittest tests.test_arch_unblock` |
| AC-121 | T03 | C-02 `unittest tests.test_milestone_scale` |
| AC-122 | T06 | C-02 `unittest tests.test_review_placeholder` |
| AC-123 | T06 | C-03 `unittest tests.test_review_debt` |
| AC-124 | T07 | C-01 `unittest tests.test_arch_schema_versions` |
| AC-125 | T07 | C-02 `unittest tests.test_impact_matrix` + `tests.test_prd_registration` + `tests.test_arch_register`；T08/C-01 复跑 |

T08 不独占任何 AC：它只复跑 AC-125 的矩阵命令作为整轮收口（`traces.ac_refs` 只有 AC-125，
主证明仍在 T07）。

## 4 rev1 补审 4 条 findings 的处置（rev2）

| # | 级别 | 处置 |
|---|---|---|
| F1 | P1 | T01/X-02 不再声称 arch 注册链会拒绝“回滚缺影响面记录”：该判据由 T05 的影响面门在 `(prd_rev,arch_rev)` 对上按 `E_IMPACT_MISSING`/major 挡住下游（C-01/C-03）；arch schema 只判 `rollback_of` 与签字。T01/D-05 与 `must_not` 同步写清边界，不删测试、不删断言 |
| F2 | P1 | T07/X-02 与 D-05 改成真实覆盖：矩阵是三档×四通道×**两个被 hold 阻塞的制品**（里程碑确认/图纸注册），PRD/ARCH 自身注册由 `POINTS` 闭集与 `tests.test_prd_registration`、`tests.test_arch_register` 两个既有注册入口测试复跑证明；C-02 实跑这三个模块 |
| F3 | P2 | W-25 改为 `dispatch#impact_gate → arch_impact#check_hold`，W-26 改为 `closure#_impact_hold_findings → arch_impact#check_hold`；新增 EP-14/EP-15 与 W-38…W-41 走真实 `flow dispatch → dispatch.once → impact_gate`、`closure check → _impact_hold_findings` 链，正反例各自绑定 |
| F4 | P2 | 历史版本断言改绑不可变快照 `arch/ARCH-0001.rev19.md`（T01/C-05、T02/C-04、T08/C-02）；T01/C-04、T08/C-03 的 `arch rebuild` 改为 `--dry-run`，不写 `arch/`；T08/C-15 明确验当前 pin 的 PRD rev33，不冒充历史 rev19 |

没有删任何 case / 交付物 / wiring 边；步骤 42→44（T08 新增 C-16/C-17），交付物 45→48
（T07 新增两个既有注册测试的交付物），wiring 37→41（修正 2 条、新增 4 条），入口 13→15。

## 5 判据到码（不新增码）

本图不新增图纸码；A2 的 39 个新码已在 `drawing_codes` 闭集与 `docs/DRAWING-CODES.md` 里。
本图只消费：`E_ARCH_PIN_UNKNOWN` / `E_ARCH_PIN_HASH` / `E_ARCH_MODULE_UNKNOWN` /
`E_ARCH_LAYER_UNKNOWN` / `E_ARCH_STALE` / `E_IMPACT_*` / `E_PLACEHOLDER_*` /
`E_REVIEW_RECORD_STALE` / `E_REVIEW_DEBT_*` / `E_MS_ARCH_*` / `E_MS_SCALE_*`。

## 6 干跑与注册前验证

- 干跑记录：`dispatch/DRW-0014/dry-run.md` 的 `## rev2 干跑`（44 步逐条 `cmd`/`exit`/输出摘要，
  缺口按 G-1…G-n 处置）。
- 副本演练：整仓拷到 `%TEMP%` 副本里跑 `drawing check --stage full`；真实账本/真仓库不跑 full。
- 注册前置（督导）：`reviews/DRW-0014.rev2.review.json`（本轮已落）+ 注册时
  `REVIEW-DEBT.json` 按督导口径登记；本图不改 `reviews/REVIEW-DEBT.json`。

<!-- codist-drawing:begin -->
