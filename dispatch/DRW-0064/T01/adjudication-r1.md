# DRW-0064/T01 首轮 propose(repair) 裁决

## 结论

worker 的写集审计成立。批准一次**有界修图后续派**，不是受理：DRW-0064 以 `repair` 升 rev2，只补三条 REQ-210 必需写链路径，然后重新派发 T01。C-01–C-08 与 AC-236 判据不放宽。

## 证据

- `blocked.md`：首轮零产品代码改动，`denylist.json` 的 `changes=[]`、`errors=[]`。
- `run/workers/7f9b7da163f242ee917179a89dc6e154/scope-audit.out`：
  1. `worker_budget.py` 解析 `dispatch.started.at` 并与注入时钟比较，T01 写集遗漏；
  2. `dispatch/M9/ledger_task_event.py` 强制 `--at` 并透传 `Ledger.append`，生效后会自拒；
  3. `review_debt.py:1613` 透传外生 `at`，T01 写集遗漏。
- 督导独立复核：
  - `supervisor_wake.py:138/189/198` → `supervisor_budget.py:328/334` → `worker_budget.py:12/17` 确为账本事件时间与时钟比较；
  - `ledger_task_event.py:47/74/92` 确为强制外生 `at`；
  - `review_debt.py:1613` 确为生产评审/裁决写链。
- 调查 `dispatch/M10/investigation-m10c-foundation-surface.md:206` 把 `worker_budget.py` 当单调秒表是误判：它比较的是 ISO 墙钟时间，不是 `time.monotonic()`。本轮以实际调用链为准。

## 修图范围

仅在 T01 `declarations.writes` 与 `modified` 增加：

1. `src/codist/worker_budget.py`：把事件时间解析/比较委托 `ledger_time_view`，保留 60 秒边界与现有预算语义。
2. `src/codist/review_debt.py`：生效后停止透传外生 `at`，保留生效前兼容、债表恢复绑定与幂等。
3. `dispatch/M9/ledger_task_event.py`：`--at` 改为可选；生效后由锁内写者盖章，生效前兼容原参数；T02 后续再增加显式谱系承接参数。

不新增任务、不改 REQ/AC、不改 C-01–C-08 命令与期望、不放宽 AST 门、不改历史账本。T02 对 `ledger_task_event.py` 的谱系接线保留。

## 后续动作

1. 记录 `terminal_resume continue`，批准本次修图后重派。
2. 生成 DRW-0064 rev2 候选并走官方 `drawing check → amend --apply`。
3. 激活 rev2/T01，归档旧唤醒包，重启受管督导重新派工。
4. 新轮仍须独立 astra @2 与督导复跑；P0/P1 未清零不得受理，更不得开 T02。
