# DRW-0004 干跑记录

## 编号缺口

1. 收口与重开的授权边界
2. 预算重开次数

## 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 授权边界 | 重开必须 capability_ref + 只能加 repair/fix |
| 2 | 重开预算 | 重开次数计入 REQ-39，超预算拒 |

rev1


## DRW-0004 rev2（证据可执行性）

把收口证据改成真实可退 0 的命令；无新增编号缺口。


## DRW-0004 rev3（@4 严判收口）

本稿 schema 升到 `codist/drawing@4`、revision 升到 3，drawing_hash 前 8 位 `975adec8`。22 条 block finding 逐条按真实承载关系关闭：不删 scope、不缩 tasks[].traces、不删交付物、不改 wiring 的 from/to/negative、不改 must_not。

| # | 缺口 | 处置 |
|---|---|---|
| 3 | 交付物没有回指 REQ（8 条 E_DELIVERABLE_NO_REQ /deliverables/j） | T01 D-01 补 REQ-73；T03 D-01 补 REQ-73/74/39，D-02 补 REQ-73/74，D-03 补 REQ-73/74；T04 D-01/D-02/D-03 各补 REQ-75；T05 收据补 REQ-73/74/75。每条都落在 scope.req_refs 内。 |
| 4 | 任务认领的 REQ 没有交付物承载（8 条 /traces/req_refs/k） | 回指后：T01 的 REQ-73 由 plan_model 的终态 fold 承载；T03 的 REQ-73 由收口/冻结链承载、REQ-74 由重开链承载、REQ-39 由 drawing 模块重开入口的预算判定承载；T04 的 REQ-75 由 prd/milestones/plan 三入口的码首行承载；T05 的 REQ-73/74/75 由 e2e 收据承载。 |
| 5 | command 型 AC 没有被本任务步骤执行（5 条 E_AC_NOT_EXECUTED） | T01 加 C-06、T03 加 C-07、T05 加 C-08/C-09/C-10；run.cmd 原样取 AC 的 verify.cmd，expect_exit 0。三条命令在写图纸前各自真跑过并退出 0。 |
| 6 | EP-01 的调用链跨属主（1 条 E_ENTRY_CROSS_AUTHORITY） | 链上 drawing#main、ledger_core#append、drawing_codes#Code 的属主是 T03（created_by），plan_model#load_prd 的属主是 T01；在 EP-01 写 resolution_by=T01，如实表达“解析归 T01、行为归 T03”，不改 created_by 抢属主。 |
| 7 | 干跑记录还停在第 2 稿，证明不了本稿（1 条干跑新鲜度 block） | 本段写明 rev3 与 drawing_hash 前 8 位；新缺口号从原有最大号 2 续到 3，且 3–7 全文唯一，原有 1、2 号一字未改。 |


## DRW-0004 rev4 缺口（第 12 轮：补 `milestones check` 入口，关 `DRW-0002` EP-11）

范围：`DRW-0004` rev4，`drawing_hash` 前 8 位 `3c63285b`。授权是 operator 2026-11-04T20:35
（“派吧，彻底收口M2”）的 A 方案第 1 条：补一条
`EP-05 = {python} -m codist.milestones check`（`created_by:"T04"`、`kind:"cli"`、`e2e` 同串、
**不新增 wiring**）。下面四条是**先跑 `--stage list`/`audit` 实测报出来的**，不是事后补的清单。

8. `rev4` 是未登记的 `(DRW-0004, 4)`，首次注册必须是 `codist/drawing@5`，rev3 的 `@4` 会被 `E_CHECK_MISSING` 拒（`declarations.register_check`：只有已登记且 hash 相同的版本才只读兼容）。
9. 新 revision 必须钉**最新已注册 PRD**（`prd_revision._check_new_revision_pins_latest`）：rev3 钉 rev16，本轮已是 rev17，不重钉会让 4 条 `traces.prd` 与顶层 `prd` 全部 `E_PRD_HASH_MISMATCH`。
10. 新增 `EP-05` 后，集成任务 T05 必须**原样执行**它的 `e2e`（`E_INTEGRATION_NOT_LAST` 对每条入口的 `(e2e.cmd, e2e.expect_exit)` 做集合包含判定）；这条命令只读，没有账本副作用。
11. `EP-05` 的 `invoke` 与 `DRW-0002` EP-11 逐字同签名，是否触发 `E_ENTRY_RELABELED`？——本图 `modules` 已声明 `milestones`（T04 是 `milestones#main` 的属主），按 `docs/DRAWING-CODES.md` §8.16 的豁免条成立，实测 `audit` 0 条。

## DRW-0004 rev4 处置

| # | 缺口 | 处置 |
|---|---|---|
| 8 | `@4` 不能用于首次注册 | 本稿升到 `codist/drawing@5` 后再注册；`audit`（as_if `@5`）在升级前就是 0 条，没有为过门禁改任何判定口径。 |
| 9 | 新 revision 要钉最新 PRD | 顶层 `prd` 与 T01/T03/T04/T05 的 `traces.prd` 统一重钉 `PRD-0001` rev17（`fbf19548…`，与 `prd/REGISTRY.json`、账本 `prd.registered`、`prd/PRD-0001.md` 四方一致），4 条 `prerequisite` 由 `prd_registered(PRD-0001,16)` 改成 17；这是机械重钉，不改 req_refs/ac_refs。 |
| 10 | 集成任务没跑新入口的 e2e | T05 追加第 9 步 `C-11 = {python} -m codist.milestones check`（exit 0，**只读**，不写 `milestone.closed`），并进 `done_when.evidence` 与 `expected`（X-06）。T05 原有 C-01…C-05/C-08…C-10 的编号、命令、顺序一字未改。 |
| 11 | 同签名入口的换属主判定 | 不写 `ref`：`milestones` 是本图声明的模块、T04 是属主，这条入口是**本图创建**的；实测 `audit` 0、`--stage full --require-checks` 0 → 不需要豁免，也没有新码被绕开。 |

复核：`rev4` 的 `drawing_hash` 前 8 位 `3c63285b`；`check --stage list` / `--stage full --require-checks` 都是 `[]`，
`audit` 0 条；`DRW-0001` 与其它已注册图一字未动。
