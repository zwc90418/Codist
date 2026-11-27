drawing_hash: f84997dacba09954f3807ced1778ce57776c2f89c1b5555c4d56befa7041ac0a
at: 2026-11-27T15:49:00+08:00
# 干跑结论：rev1 首次注册，写集 4 个文件、单 repair 任务

## 为什么出这张图

`DRW-0028/T01` 已连续 11 轮评审只留 P2/P3，被判 `pause("repair")` 后重派、再冒新 P2，收不了口。
账面原因不是修不完，而是三处断言与已注册契约不一致：结论分级把开放 P2 判 `fail`、督导验收把任意 P2 当阻断、
验收链从不把 P2 落进 `reviews/P2-DEBT.json`。本图只修这三处，不改任何门的宽度。

## 缺口清单

1. [P2] **`supervisor_wake.py` 属主是 `DRW-0025`，`review_schema.py` 属主是 `DRW-0016`**：
   本图按 DEC-01 移交表在 `handover` 里接手这两个模块的 T01 写权，`capability_ref` 记操作员 2026-11-27 授权。
2. [P2] **写集与 `DRW-0028` 在途轮相邻**：本图不碰 `ledger_view`/`supervisor_preview`/`worker`/`worker_prompt`/
   `drawing_inputs`/`review_lenses`；两条链靠「压栈 + 弹回」串行，不并发写同一文件。
3. [P2] **`reviews/P2-DEBT.json` 首次真正落代码任务的债**：条目 id 必须带派发前缀，否则与历史 `F-01` 撞名被吞。
   处置：实现按 `id=<dispatch_id>:<finding_id>` 落账，用例断言前缀。
4. [P2] **`--at` 提示不在这张图**：`worker_prompt.py` 已在 `DRW-0028/T01` 写集内，按操作员指令回到那张图补，
   本图不重复占用同一文件。
5. [P3] **AC-200 是 cases 型**：c1–c4 四条验收命令全部原样放进 steps 3–6 执行（只读回归），不改那三个通道切换用例。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`handover` 两条 + 说明段；不改 ARCH。 |
| 2 | 已闭环：写集互斥，靠 REQ-173 压栈串行。 |
| 3 | 已闭环：实现按派发前缀落债，`P2Debt` 用例断言。 |
| 4 | 已闭环：本图不声明 `worker_prompt.py`，回 `DRW-0028` 收尾轮补。 |
| 5 | 已闭环：steps 3–6 原样复用 AC-200/c1–c4 的命令，禁写集覆盖那三个用例。 |

## 我确认没问题的点

- 只有一个 `repair` 任务、三处断言、4 个写集文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- `submit.py`、`review.py`、`review_report.py`、`review_debt.py` 与 `DRW-0028` 的在途文件都在禁写集里。
- 判据只收窄不放宽：P0/P1、argue、P2 漏项、收口清零四处各有用例兜住。
