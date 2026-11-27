drawing_hash: ef6c2503f9fbf89926f9436f7a938fbc72e601684e5db431e890340083bb2afa
at: 2026-11-27T00:30:00+08:00
# 干跑结论：rev2 只改写集与配线，任务/AC/命令/禁写集不变

## 为什么出这一版

T01 修轮 5 做完 D+ 四条改造（结构化只读引用、去账本排他锁、去提交后回滚、错误分类按对象域断开）后仍是 397/400 行，
T02 只剩 3 行余量，必然撞 400 行上限。根因是三处共用底座在写集外重复实现，且 `supervisor_loop.py`（400/400）、
`ledger_view.py`（397/400）已无余量承接。rev2 只做一件事：把 T01 的写集扩到既有 `service` 模块
`src/codist/worker_prompt.py`（153/400）与 `src/codist/worker.py`（改为调用同一函数、净减），
让共用底座下沉、预派生文件回收到 ≤240 行为 T02 留空间。

## 缺口清单

1. [P2] **模块转正不在本图内做**：`supervisor_preview`（service）与 `supervisor_brief`（io）仍为 `planned`，
   施工完成后由督导单开 ARCH 修订转 `existing`，否则 `09-closure` 报 `E_ARCH_MODULE_UNMAPPED`。沿用 rev1 口径。
2. [P2] **`worker_prompt` 职责变宽**：它原职责是 worker 提示词，rev2 之后同时承载权威快照严格读取与 L1/L2 投影，
   语义变宽是有意的（避免新开模块命中 ARCH 禁区）；R6 报告里必须写清边界，评审按「共用底座」判。
3. [P2] **W-07 是新增配线**：preview 与真实首派必须同源同字节；端到端与反例两条用例由 R6 落地，未落地前不算回归。
4. [P2] **评审占位缺失（注册动作本身）**：`E_PLACEHOLDER_MISSING`，注册后落 `reviews/DRW-0028.rev2.placeholder.json`。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：收口批一次性转正，本图不自行改 ARCH。 |
| 2 | 已闭环：写进 R6 指导的边界段与报告要求。 |
| 3 | 已闭环：R6 交付 `test_prompt_matches_dispatch` 与 `test_prompt_source_divergence_rejected` 两条用例。 |
| 4 | 已闭环：注册同批写占位并登记 `REVIEW-DEBT`。 |

## 我确认没问题的点

- T02–T04 的任务数、`steps[].run.cmd`、`expect_exit`、AC 映射与禁写集一字未动。
- 本次只改 `revision`、`architecture.arch`（rev46 重钉）、`architecture.modules`（补登既有 `worker_prompt`）、
  `architecture.wiring`（新增 W-07）与 T01 `declarations.modified`（四个文件），外加前文一段 rev2 说明。
- 层图、ADR、technology、PRD pin 未动。
