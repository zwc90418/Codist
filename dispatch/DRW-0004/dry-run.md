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


## DRW-0004 rev5 干跑（REQ-74 三条缺口 + close/reopen + EP-01 真命令）

对象：`DRW-0004` 第 5 稿（`revision: 5`，仍是 `codist/drawing@5`；`@6` 留给 A5）。
候选：`dispatch/M3/A3/DRW-0004.rev5.candidate.md`；`drawing_hash` 前 8 位 `73fd1522`。
本轮**没有**改 `drawings/DRW-0004.md`，也没有写真实账本；候选由督导应用后再注册。

判据映射（REQ-74 / AC-93）：

| 要求 | 落点 | 判据 |
|---|---|---|
| 重开后重新取得写权 | `drawing_checks.reopen_state` + `drawing.drawing_closed` | 最近一次 `drawing.closed` 之后有 `drawing.reopened` → 不冻结；再收口后才重新冻结 |
| 重开只加 repair / fix-only | `drawing_checks.check_reopen` + `E_REOPEN_TASK_KIND` | 新增任务 `kind` 只许 `repair` / `fix-only` |
| 已受理 traces / 断言不可改 | `drawing_checks.check_reopen` + `E_REOPEN_ACCEPTED_CHANGED` | 已受理任务与收口版产物逐字比较（整任务冻结，含 steps/deliverables）；产物缺失或不可信 fail-closed |
| 已交出的模块不能抢回 | `drawing_checks._check_reclaim` + `E_REOPEN_OWNER_RECLAIM` | 收口快照里 `to_drawing != 本图` 且承接图已注册的模块，重开后不再向外移交、也没有新 `handover` 指回本图 + 账本 `operator.override`（scope={drawing_id, module}）即拒 |
| close / reopen 真写事件 | `codist.drawing close/reopen` | `drawing.closed` 带 reason/scope/capability_ref/写权去向；`drawing.reopened` 带 reason/批准人/capability_ref/范围；重开 ≥3 拒 |
| EP-01 不再是 `--help` | 候选 EP-01 与 W-01 | `{python} -m codist.drawing check --stage list drawings/DRW-0004.md`，e2e 同签名，真跑 `check` 业务路径 |

## DRW-0004 rev5 缺口与处置

12. `EP-01` 的 `--help` 只证明 argparse 能启动，没有进入 `check` 业务路径。
13. `drawing_closed` 没把“之后发生过 `drawing.reopened`”算进判定，重开后仍被判冻结。
14. 没有检查器判“重开后只能加 repair/fix-only、已受理 traces 与断言不可改”。
15. “重开的图不能把已交出去的模块抢回来”没有断言。
16. `codist.drawing` 没有真实写入口：REQ-74 的 close/reopen 只能靠测试直接调函数。
17. 本轮候选还没有自己的干跑段（本段补齐，编号续到 12–17）。

| # | 缺口 | 处置 |
|---|---|---|
| 12 | EP-01 弱证据 | 候选把 EP-01 的 `invoke`/`e2e` 与 W-01 的 `e2e` 换成 `{python} -m codist.drawing check --stage list drawings/DRW-0004.md`；它真跑 `check_file` 的 list 路径并退 0，不是 `--help`。 |
| 13 | 重开后仍冻结 | 收口/重开状态改按事件先后判：最后一次重开晚于最后一次收口即恢复写权；新增测试锁正例与反例（另一张图的重开不解冻、再收口重新冻结）。 |
| 14 | repair-only 与已受理不可改 | 新增检查器只读已受理事件与收口 revision 的已注册产物；build 拒、repair/fix-only 过、已受理任务任何字段改动或删除拒；产物缺失 fail-closed。 |
| 15 | 写权回收 | 收口事件记录 `handover` 快照；重开后不再向外移交、也没有指回本图的新 `handover` 即拒；收回还要账本里的 `operator.override`（scope={drawing_id, module}），图内自述不算批准。 |
| 16 | 缺写入口 | 新增 `codist.drawing close` 与重开两个子命令（分别写收口/重开事件，要求 reason/capability_ref；重开另要批准人与范围，≥3 次拒）；CLI 只写 `--root` 指定的账本，测试用临时 root。候选加 EP-06/EP-07 与 W-08/W-09，e2e 指向 `tests/fixtures/close-cycle`，不碰真实账本。 |
| 17 | 干跑段缺失 | 本段写明 rev5、候选路径、`drawing_hash` 前 8 位、判据映射与 12–17 的处置；缺口编号续在 rev4 的 11 之后。 |

复核：`check --stage list dispatch/M3/A3/DRW-0004.rev5.candidate.md --root <仓库根>` → `pass`，exit 0（见 `dispatch/M3/A3/report.md`）。

