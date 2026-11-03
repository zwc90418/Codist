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
