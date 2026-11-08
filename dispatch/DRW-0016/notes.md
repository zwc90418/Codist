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
