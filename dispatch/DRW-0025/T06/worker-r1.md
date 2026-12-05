root agent idle; waiting up to 2h0m0s for 1 background task(s)
正在等待本轮定向回归与架构检查任务完成后继续收紧 `supervisor_budget.py` 行数至 400 行以内。
正在执行 T06 的 02–06 步门禁、定向回归测试套件及 `codist.arch check`，完成后将核验结果并进入只读自评审。
六步门禁、43 项定向回归与 `codist.arch check` 已全部通过（`supervisor_budget.py` 385 行、`supervisor.py` 383 行）。正在运行只读自评审（`dispatch/DRW-0025/T06/codex-r1.md`），落盘后将处理全部 P0/P1/P2 findings 并生成 `report.md`。
已完成白名单内 7 项评审问题（P1-2、P1-5、P1-6、P1-7、P2-1、P2-2、P2-3）的加固修改并将两文件收紧至 400 行以内，正在跑 R2 复核门禁与架构检查；完成后将落盘 `blocked.md` 向督导申请白名单外接缝裁定。
**结论：`STATUS: blocked`（`PROPOSE: fix-only`）**，已落盘 [blocked.md](file:///F:/codist/dispatch/DRW-0025/T06/blocked.md)（未创建 `report.md`），停手待督导裁定白名单外生产接缝。

### 现状摘要

1. **已完成并在白名单内验证**：
   - [supervisor_budget.py](file:///F:/codist/src/codist/supervisor_budget.py)（397 行，domain 层，复用 `worker_budget.budget_exceeded` + 注入时钟，零 `service`/`io`/`cli`/`subprocess`/系统墙钟依赖）。
   - [supervisor.py](file:///F:/codist/src/codist/supervisor.py)（392 行，接入 `intervene --action kill|extend --extra-seconds N [--dispatch-id] [--wake-id] [--idempotency-key] [--wait-timeout-s]`）。
   - [test_supervisor_budget.py](file:///F:/codist/tests/test_supervisor_budget.py)（先红后绿，`01-C-01-red.out` 为真实 `AssertionError` 且 mtime 早于实现；AC-202/c2 达限进程存活断言在 [test_supervisor_budget.py](file:///F:/codist/tests/test_supervisor_budget.py#L491-L494) 与 [test_supervisor_budget.py](file:///F:/codist/tests/test_supervisor_budget.py#L557-L560)）。
   - 同步只读自评审 [codex-r1.md](file:///F:/codist/dispatch/DRW-0025/T06/codex-r1.md)（`gpt-6.2-astra`）报 `FAIL (P0=0, P1=7, P2=3, P3=0)`；**白名单内可修的 7 项（P1-2、P1-5、P1-6、P1-7、P2-1、P2-2、P2-3）已全部修复**，R2 六步门禁 + 43 项定向回归 + `codist.arch check` 全部退出 0（详见 [gates.log](file:///F:/codist/dispatch/DRW-0025/T06/run/gates.log)）。

2. **卡点（触发硬规矩 1，须改白名单外文件）**：
   - **P1-1**：[supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L265) 与 [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L310) 硬编码 `budget_for("code")`，不读 `SupervisorBudget` 延长后的水位也不带实时 `status.json`/`stream.log` 尾。
   - **P1-3**：[channel_adapter.py](file:///F:/codist/src/codist/channel_adapter.py#L232) 直接把 `timeout_s` 传给进程运行器，在 AC-202/c3 状态 2（已到 `timeout_s` 但失联宽限未满）会先于宽限期直接强杀。
   - **P1-4**：[supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L225-L251) 派发与收尾未接 `SupervisorBudget` 值班熔断门控（且该文件已满 400 行）。

3. **请督导二选一拍板**：
   - **方案 A（推荐，`PROPOSE: fix-only`）**：扩展写集白名单至 `src/codist/supervisor_wake.py` 与 `src/codist/channel_adapter.py`，打通常驻循环真实软预算/三态/熔断闭环后复跑 `codex-r2.md` 收口。
   - **方案 B（`PROPOSE: continue`）**：按 `DRW-0025` T06 `not_consumed` 边界确认将常驻接线顺延至 M9b，仅基于当前 3 文件复跑 `codex-r2.md` 核验 7 项修复后写 `report.md`。
