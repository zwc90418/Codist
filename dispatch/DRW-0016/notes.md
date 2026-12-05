# DRW-0016 草案自检记录（2026-11-08）

> 本文件是本轮**只写草稿**的自检与判断记录，不是图纸、不是收据、不写账本。
> 图纸正文：`dispatch/DRW-0016/draft.md`（`codist/drawing@6`，DRW-0016 rev1，M6，8 个模块，5 个任务）。
> 本稿的 `drawing_hash` = `78ec68e47aedbee17b662ad0ef3c8bcf468ffaed76225ebff95584e8ce33bc2a`。

## 1 结论

`{python} -m codist drawing check dispatch/DRW-0016/draft.md --stage list` → **退 2**，
剩 **2 条 block**，都是督导侧的前置记录（见 §2），图本身 **0 条**；
另有 **3 条 `W_ARTIFACT_UNUSED_EXEMPT`** 警告（显式豁免，不改退出码）。

## 2 两条未清的 block（码 + 原文 + 归属）

| # | 码 | path | 原文（逐字） | 归属与消法 |
|---|---|---|---|---|
| 1 | `E_DECISION_MISSING` | `/prd` | `REQ-78/79/80/81：PRD-0001 rev23 还没有任何已注册图钉它，但没有独立评审记录 reviews/PRD-0001.rev23.review.json；缺记录不得注册` | 督导（已确认另开一路做）。代码依据：`prd_revision.review_gate`（:824-837）在"没有任何已注册图钉该 PRD 版本"时强制要独立评审记录；`_m4_placeholder_waiver`（:783）只豁免 `prd.registered` seq 早于生效点（171）的版本，rev23 是 **seq 190**，占位豁免不适用。 |
| 2 | `E_PLACEHOLDER_MISSING` | `/` | `DRW-0016 rev1 既没有占位（DRW-0016.rev1.placeholder.json）也没有评审记录（DRW-0016.rev1.review.json）：注册前必须落一条` | 督导（已确认自己补）。占位由 `drawing_arch_pin.check_impact_gate` 要求，`E_PLACEHOLDER_CREATOR` 只认 `operator`/`supervisor`；worker 自己写就是 A4/REQ-110 要修的"代签"，所以没写。 |

**没有为了退 0 去写 `reviews/**` 或改 `arch/**`。**

## 3 我对任务书做的偏离（每条给理由）

1. **AC 的 step `expect_exit` 用 PRD 的 2，不用 0。** 7 条 AC 全是负例夹具，PRD 里写的就是
   `expect_exit: 2`。把"必须被拒"的命令写成退 0，是在合同里把拒收谎报成通过
   （`closure_model` 明确支持 `expect_exit=2` 的夹具负例）。其余所有 step 一律 0。
2. **入口 `invoke` 写具体命令，不写 `FILE` / `[--resign] FILE` 占位符。** 校验器剥掉 `[...]` 可选段后按
   **逐参数相同**判定步骤是否执行入口命令；`FILE` 不是通配符，没有任何 step 能逐字匹配它 →
   `E_WIRING_UNWALKED`。所以 EP-04 = `prd confirm --resign prd/PRD-0001.md`（confirm 的 `--resign` 形态），
   EP-05/06 = `drawing check <夹具> --stage list`（drawing check 的 `FILE --stage list` 形态）。
3. **8 个模块，不是 9 个。** 任务表逐行数：T01 2 + T02 2 + T03 2 + T04 1 + T05 1 = 8 个文件。
4. **T01 的第二个模块按督导指示用 `ledger_core`，不用 `ledger_shapes`。** ARCH-0001 rev9 的 82 个模块里
   没有 `ledger_shapes`，而 `ledger_core.validate_payload`（`ledger_core.py:220`）正是"未知事件类型与缺字段
   一律拒"的入口，`review.waived` / `grant.recorded` 的形状登记必须经过它，属主写 T01 成立。
   **遗留事实（下一轮要处理，不在本图写权内）**：形状表本身在 `src/codist/ledger_shapes.py`，
   该文件既不在 ARCH 的模块表里、也没有任何已注册图纸声明它（`ledger_core:8,229` 直接导入它）。
   建议某一轮 `arch register` 升版把它登记成 `domain` 模块；本轮按督导裁定只认 `ledger_core`。
5. **T05 也认领 REQ-110 / AC-134。** `E_TRACE_EMPTY` 要求每个任务至少 1 条 req + 1 条 ac，而 AC 只能来自
   本图 scope；"授权事件入账"（T01）与"授权在 `milestone_confirm` 可用"（T05）是 REQ-110 的两半，
   T05 因此复跑一次 AC-134 的闭集校验作为它那半的前提。T05 的交付物仍按 `infrastructure{owner:"supervisor"}` 登记。
6. **三条 `codist drawing check` 入口的 `created_by` 统一写 T01，其中两条 `resolution_by:["T03"]`。**
   见 §4 (a)：同 CLI 家族的入口会被 `E_STEP_USES_LATER_ENTRYPOINT` 互撞；T01 无依赖又必须跑 AC-132，
   只能把家族出口契约收敛到 T01，再用 `resolution_by` 把两条夹具的**行为属主**写成 T03
   （`@5` 的双属主机制，不是换属主；`E_ENTRY_CROSS_AUTHORITY` 与 `E_RESOLUTION_ORDER` 都按此判过）。

## 4 疑似工具缺陷 / 判据口子（不改图，只报）

- **(a) `E_STEP_USES_LATER_ENTRYPOINT` 的签名太粗**：`drawing_relations._command_signature` 只取
  `(模块, 第一个非旗标 token)`，于是 `codist drawing check <任意路径> --stage list` 全部折叠成
  `("codist","drawing")`。同族入口由不同任务创建时，**任何一族内的 step 都会把后置创建者报成"用了后置入口"**，
  哪怕两条命令的参数完全不同。后果：同一 CLI 家族的入口必须由同一个（或依赖闭包内的）任务创建，
  与"入口由真正实现它的任务创建"直接冲突——本图 §3.6 的 `resolution_by` 就是被这条逼出来的。
  建议：签名带上子命令链与定位参数，或把"家族判定"与"后置入口判定"分开。
- **(b) `authority_of` / `produces` 指向未在 `architecture.modules` 声明的模块不报任何码**：
  `drawing_arch.check_wiring` 的合法节点就是 authority 字符串本身，不回头核"该符号的模块是否本图已声明"；
  `drawing_arch_pin` 只核**已声明**模块是否在 ARCH 里。于是"声明符号但模块不进 modules"能同时绕过
  `E_ARCH_MODULE_UNKNOWN` 与 `E_MODULE_UNREACHABLE`。这条我这轮**没有用**（`ledger_shapes` 的处置是
  按督导裁定换成 `ledger_core`，不是靠它绕），但它是个真实的口子。
- **(c) 文档口径与校验器不一致**：码表 §8.6 / skill 的示例把入口写成 `... [--resign] FILE` 这种带占位符的形态，
  但校验器按逐参数相同匹配步骤，占位符永远匹配不上（见 §3.2）。要么文档改成"invoke 必须写一条真实可跑的具体命令"，
  要么校验器支持占位符。

## 5 本图没做的事 / 注册前还缺什么

- 没写实现、没写测试代码；没碰 `drawings/`、`ledger/`、`reviews/`、`arch/`、`git`；机器块里**没有 `confirmation`**
  （签名是督导权限，`--stage list` 不判签名，`--stage full` 在签名前报 `E_CONFIRMATION_MISSING` 是预期）。
- 两条督导前置记录补齐后 `--stage list` 应为 **0**；首次注册另需 `dispatch/DRW-0016/dry-run.md`
  （`E_DRY_RUN_MISSING` 只在块与 `drawings/DRW-0016.md` 一致时判，本稿在 `dispatch/DRW-0016/draft.md`，故这轮不报）。
- 占位若要绑定本稿，`artifact.hash` 必须等于 §1 里的 `drawing_hash`，否则报 `E_REVIEW_RECORD_STALE`。

## 6 本稿的分工与认领（速查）

| 任务 | 模块 | REQ | AC |
|---|---|---|---|
| T01 记录层 | review_placeholder / ledger_core | REQ-108 / REQ-110 | AC-132 / AC-134 |
| T02 PRD 链 | prd / prd_registration | REQ-109 / REQ-111 | AC-133 / AC-135 |
| T03 图纸链 | drawing / drawing_selfproof | REQ-112 / REQ-113 | AC-136 / AC-137 |
| T04 里程碑链 | milestones | REQ-114 | AC-138 |
| T05 影响面通道④ | arch_impact | REQ-110（无独占 REQ，交付物登记 infrastructure） | AC-134（复跑） |

依赖：T01 无依赖；T02←T01；T03←T02；T04←T02；T05←T01。

---

# rev2（PRD rev26 / ARCH rev12）改了什么

> 本轮只改 `dispatch/DRW-0016/draft.md`（图纸）与本文件；没动 `drawings/`、`reviews/`、`arch/`、`prd/`、
> `ledger/`、`docs/`，也没注册、没写账本、没 commit。
> 上面 §1–§6 是 rev1 的自检记录，保留原样；rev1 的 5 任务口径以本轮为准作废。

## 1 为什么 5 → 6 个任务

判据变了，切法就得跟着变：rev1 按「文件归属」切（记录层 / PRD 链 / 图纸链 / 里程碑链 / 影响面），
那是 `@5` 及以前「一条 AC = 一条命令 = 一个退出码」的切法。REQ-115 之后**一条 AC 是若干条 case 的集合**，
按文件切会把一条 AC 的 case 摊到两个任务里，认领人就没法「整条认领」——这正是 REQ-115 的硬要求。

rev2 改成按「一条验收的全部 case 落在同一个任务」切，6 个任务各自的 (REQ, AC) 集合互不相交（T06 例外，见 §2）：

| 任务 | 为什么单独成任务 | REQ | AC（整条认领） |
|---|---|---|---|
| T01 cases 契约与执行 | cases 的**形状判定**（closure_model / prd_schema）与**逐条执行**（closure）必须同一处定，否则出图与收口各写一套 | REQ-115 / REQ-116 | AC-139 / AC-140 |
| T02 评审记录与签名身份 | 两件事都是「一条记录/一次签名里谁说了什么」：conclusion/reviewer/at/scope 与 by/confirmed_by/validator 是同一张表的字段 | REQ-108 / REQ-109 | AC-132 / AC-133 |
| T03 豁免/授权入账与重签 | 都是**往账本里追加一条可核事实**（review.waived / grant.recorded / 新签名 + 旧签名入史） | REQ-110 / REQ-111 | AC-134 / AC-135 |
| T04 AC 门与入口生产者 | 都是**出图侧 fail-closed**：一个判 AC 能不能解析，一个判入口有没有人交付 | REQ-112 / REQ-113 | AC-136 / AC-137 |
| T05 上游 pin 与里程碑确认 | REQ-114 的三个消费点（图纸取 hash / 里程碑读 pin / 三方对账）本来就是一条判据链 | REQ-114 | AC-138 |
| T06 影响面通道④ | 基础设施缺陷修复（N1），无独占 REQ，见 §2 | — | AC-134（复跑前提，不是第二条认领） |

两条可复核的切法约束：

1. 9 条 AC 各自恰好落在一个任务的 `traces.ac_refs` 里（唯一例外是 T06 的 AC-134 复跑，见 §2/§4.5）；
2. 每个任务的 `steps` 跑的就是它自己认领的那组 case **类**（`tests.test_audit_fixes.<Class>`），
   不跑别人的验收，也不靠一条命令冒充「正例过 + 反例拒」。

**依赖为什么全挂 T01**：T01 是唯一无依赖任务（`entry`），cases 契约是其余 8 条 AC 的共同判据上游；
T02…T05 不再像 rev1 那样 T03←T02、T04←T02——rev2 里 PRD 身份（T02）不再是出图门（T04）的判据来源，
两者只共同消费 cases 契约，多挂一条边就是假的排序理由（`W_ORDER_DECLARED_ONLY` 本来就在提这件事）。

**T06 那条边不是可选的**：任务书允许「T06 独立，或 `after:["T01"]`」。选了后者，因为
`drawing_graph.check_reachability` 会把从 `entry` 不可达的任务判成 `E_ENTRY_UNREACHABLE`（block）——
空依赖的 T06 直接不可注册。并行性靠的是「它不阻塞 T02…T05」，不是靠空依赖。

## 2 T06 为什么不带 REQ（以及它的 traces 为什么仍写着 REQ-110 / AC-134）

- N1（`grant_allows` 在 `milestone_confirm` 传 `None`）是**既有判据的缺陷修复**，不产生新需求；
  有需求的那一半（授权入账与可用）本来就是 REQ-110 / AC-134，rev2 把那一半连整条 AC 交给 T03。
- 所以 T06 的代码、测试、夹具交付物全部按 `infrastructure{owner:"supervisor", reason}` 登记（不写 `req_refs`），
  写法照抄既有图纸：`DRW-0001` D-12/D-13、`DRW-0012` D-05/D-06、`DRW-0005` D-02。
- **但校验器写不出「零 REQ 任务」**：`drawing_graph.check_traces` 对每个任务强制
  `traces{req_refs≥1, ac_refs≥1}`（`E_TRACE_EMPTY`，block）；`drawing_selfproof.check_deliverable_trace`
  又要求 traces 里的每条 req 都有交付物 `req_refs` 回指（`E_DELIVERABLE_NO_REQ`，block）。
  两条都不看任务是不是基础设施。
- 处置：T06 的 `traces` 写 `REQ-110` / `AC-134` 当**复跑前提**，只有收据（D-06）写 `req_refs:["REQ-110"]`
  作回指锚点，其余全部 infrastructure。AC-134 的整条认领人仍是 T03，T06 不构成第二条「认领」。
- 如果评审仍认为这算重复认领，唯一干净的出路是给「无 REQ 的基础设施任务」加一条校验器例外
  （新码或 `E_TRACE_EMPTY` 的豁免），不在本图写权内——任务书也正是让我「照既有写法，别自创」，我没自创码。

## 3 顺手改掉的其它口径（每条给理由）

1. **模块 8 → 11**：新增 `closure`、`closure_model`（逐条执行与收据模型）、`prd_schema`（cases 形状判定落在 PRD 侧），
   其余 8 个沿用 rev1。11 个 id 都在 ARCH-0001 rev12 的 `modules[]` 里，层取 ARCH 的声明（`E_ARCH_MODULE_UNKNOWN` 会拒不在表里的 id）。
2. **`touches` 改成真实触发词**：rev1 把模块 id 写进 `touches`，而 `drawing_arch.DECL_TRIGGERS` 只认
   `errors / persistence / time / config / state / output / typing / contract / retire`——写模块名等于一个触发词都没声明，
   正是审计表 D3 那条「少写一个 touches 词就免掉一类合同」的口子。rev2 写真实触发词并补齐对应 `declarations`
   （T01 output/errors、T02 time/errors、T03 persistence/time/errors、T04 errors、T05 output、T06 errors）。
   **代价**：「本任务改哪些文件」不再由 touches 表达，改由 `architecture.modules` + `declarations.authority_of` 表达。
3. **入口 8 → 7 条，且全部用点号模块名**（`{python} -m codist.drawing check …`，不是 `-m codist drawing check`）：
   `drawing_selfproof._resolves` 取 `-m` 后**第一个 token** 当模块名，`-m codist drawing …` 的模块名是 `codist`，
   永远匹配不到已声明模块 `codist.drawing`，只能靠「逐参数与某条 invoke 完全一致」过 `E_STEP_CMD_UNRESOLVED`。
   rev1 因此不得不为每个绘图夹具单开一条入口；点号形态下同一模块的不同夹具命令都能解析。
4. **每条入口都有一条 `from: entrypoint:EP-xx` 的 wiring**：满足 `E_WIRING_UNWALKED`，
   同时让 `E_ENTRY_RELABELED`（同 CLI 家族换属主）的豁免成立——本图 7 条入口都落在已注册的 CLI 家族里。
5. **三条 `resolution_by`**（创建者 ≠ 链上属主，双属主记录，不是换属主）：
   EP-01 `["T04"]`（出图检查的行为属主是 T04 的 `drawing#check_file`）、
   EP-02 `["T01"]`（`prd check` 的 cases 契约判定属主是 T01 的 `prd_schema#check_cases_contract`）、
   EP-04 `["T03"]`（`prd confirm --resign` 的重签分支属主是 T03 的 `prd#resign`）。
   三处的顺序都是「首次触达顺序去掉 created_by」，`entry_authority.check_ordered` 逐项核过。
6. **不写任何 `produces` / `consumes`**：属主与调用方向由 `authority_of` + wiring 表达；不写显式产物就没有
   `E_ARTIFACT_UNUSED` 要豁免，也没有 rev1 那 3 条 `W_ARTIFACT_UNUSED_EXEMPT` 的假豁免。
   **代价**：产物闭包这一层证据比 rev1 弱（rev1 有 3 条 not_consumed）。这一条请评审定夺：
   要恢复的话，最省的是给 `drawing#check_file` / `milestones#check` / `arch_impact#grant_allows` 三条补
   `produces + not_consumed{owner,reason}`，代价是 3 条 warning 与 3 条 `W_ORDER_DECLARED_ONLY`（或再补 consumes）。
7. **`expect_exit` 的用法**：AC 的 case 命令一律退 0（PRD 就是这么写的，断言在测试体内）；
   只有「夹具必须被拒」的入口步骤写 2（`tests/fixtures/audit/no-src/…`、`ghost-entry/…`、`stale-prd`、
   `identity/…`）。把「必须被拒」写成退 0，就是在合同里把拒收谎报成通过。

## 4 发现但不敢下结论的图纸字段问题

1. **任务没有 `owner` 字段**。任务书要求每个任务有 `owner`，但 `drawing_schema.TASK_KEYS` 的闭集是
   `task_id/title/kind/depends_on/order_reason/prerequisite/steps/done_when/deliverables/expected/must_not/traces/touches/declarations`，
   写 `owner` 直接 `E_FIELD_UNKNOWN`。`owner` 在本 schema 里只出现在 `not_consumed{owner,reason}` 与
   `infrastructure{owner,reason}` 里。我按闭集写、没自创；若任务书本意是「每个交付物都要有归宿」，
   那已经满足（T06 全 infrastructure，其余按 `req_refs`）。
2. **任务级没有 `scope` / `modules` / `path_prefix`**。这三样都在图纸级：`architecture.modules[]` 带 `path_prefix`，
   任务只通过 `touches` 与 `declarations.authority_of` 指向模块。「每个任务自己的模块清单」在 `@6` 里不存在。
3. **`declarations.created` 没有校验者**：`drawing check` 完全不判它（只被 ownership 的写权推导读），
   写不存在的路径、或该新建却不写，都不报码。所以只有 T01/T02/T03/T04/T05/T06 里真正新建夹具的条目写了 `created`，
   改既有文件的任务没写——这件事只能靠评审看。
4. **同一个测试文件被 6 个任务共同交付**：`tests/test_audit_fixes.py` 是 9 条 AC 唯一指向的文件
   （`tests.test_audit_fixes.<Class>.<method>`），却已经存在于工作树、且不属于任何已注册图纸，
   所以它出现在 T01…T06 的 `deliverables` 里、但谁的 `declarations.created` 都没有它。schema 没有「共同交付」的写法。
5. **没有 REQ 的任务写不出来**（§2 的机器侧根因）：`E_TRACE_EMPTY` + `E_DELIVERABLE_NO_REQ` 联手把
   「基础设施任务」逼成「必须挂一条别人的 REQ」。这不是形状问题，是判据缺口，我不敢自行加豁免码。
6. **旧 PRD pin 可能静默通过**：`check_prd_consistency` 只核 registry/账本/产物三处的内容 hash，
   `prd.rev` 是不是最新在 `--stage list` 里不单独判；这次漂移是靠 `E_ARCH_STALE` 暴露的。
   如果 PRD 升版而 ARCH 没动，图纸钉旧 PRD 版本会不会静默过门？我没敢断言是缺陷，先记下。
7. **`--stage list` 与 `--stage full` 的差**：full 只多一条 `E_CONFIRMATION_MISSING`（签名是督导的动作）。
   本稿不含 `confirmation`；`--stage list` 不判签名，属预期。

## 5 验证（实际跑，逐字）

```
$env:PYTHONPATH='F:\codist\src'
py -3 -m codist.drawing check dispatch/DRW-0016/draft.md --stage list
```

**exit 2，3 条 block、0 条 warning**，图本身 0 条：

| # | 码 | path | 原文要点 | 归属 |
|---|---|---|---|---|
| 1 | `E_DECISION_MISSING` | `/prd` | PRD-0001 rev26 还没有任何已注册图钉它，也没有 `reviews/PRD-0001.rev26.review.json` | 督导 |
| 2 | `E_ARCH_STALE` | `/architecture/arch/revision` | ARCH-0001 已注册到 rev13；本图 pin 的仍是 rev12 的内容 hash | **pin 漂移**（见 §6） |
| 3 | `E_PLACEHOLDER_MISSING` | `/` | DRW-0016 rev1 既无占位也无评审记录 | 督导 |

没有为了退 0 去写 `reviews/**`、改 `arch/**`、摘掉验收或自创豁免码。

## 6 pin 漂移（本轮的实测事实，注册前必须处理）

任务书给的是 `PRD-0001 rev26 / ARCH-0001 rev12`，按原样写进机器块。核稿过程中账本**又前进了两版**：

| 事实 | 值 | 账本 seq |
|---|---|---|
| PRD-0001 rev27 | `7b6cda073dbb4f1e0bc72891fb942e5edecd142f4ae010f2c8dc5df5cbea93c4` | 202 |
| ARCH-0001 rev13 | `a5482b66781028a05618c78ad045aca1226bf56719a7fd2916139173e02c1741` | 203 |
| `docs/plan.milestones.json` | 已钉 rev27 / rev13 | — |

rev27 仍是 116 REQ / 140 AC，REQ-115/116 只是措辞更细，AC-132…140 的 case 命令逐字相同。

**注册前要么按任务书升一版重钉、要么把这两处换成上表的值**（`prd` 与 `architecture.arch`），否则
`E_ARCH_STALE` 会一直挡着，REQ-114 的「PRD / ARCH / 计划三方 pin 一致」也不成立。我没有替任务书改口径，
是因为 pin 是这一版唯一的「钉住哪一版上游」声明，改它等于换合同对象，必须由督导定。

## 7 本稿的分工与认领（速查，取代 §6）

| 任务 | 模块（authority_of） | REQ | AC |
|---|---|---|---|
| T01 cases 契约与执行 | closure / closure_model / prd_schema / drawing_selfproof | REQ-115 / REQ-116 | AC-139 / AC-140 |
| T02 评审记录与签名身份 | review_placeholder / prd#check_file / prd#confirm / prd_registration | REQ-108 / REQ-109 | AC-132 / AC-133 |
| T03 豁免/授权入账与重签 | ledger_core / prd#resign | REQ-110 / REQ-111 | AC-134 / AC-135 |
| T04 AC 门与入口生产者 | drawing / drawing_selfproof#check_selfproof | REQ-112 / REQ-113 | AC-136 / AC-137 |
| T05 上游 pin 与里程碑确认 | milestones | REQ-114 | AC-138 |
| T06 通道④（基础设施，无独占 REQ） | arch_impact | —（收据回指 REQ-110） | AC-134（复跑前提，整条认领人是 T03） |

依赖：T01 无依赖（`entry`）；T02…T06 ← T01。入口 7 条、wiring 15 条、模块 11 个、authority 14 个（无孤儿）。
`drawing_hash` = `c41d30ed370af91e532837396a3a9965ee1e60a88359380db92e46892292d046`（只算机器块，改正文不影响）。

首次注册另需 `dispatch/DRW-0016/dry-run.md`：`E_DRY_RUN_MISSING` 只在块与 `drawings/DRW-0016.md` 一致时判，
本稿在 `dispatch/DRW-0016/draft.md`，故这轮不报。若要先把占位/评审记录绑到本稿，
`artifact.hash` 必须等于上面的 `drawing_hash`，否则报 `E_REVIEW_RECORD_STALE`。
