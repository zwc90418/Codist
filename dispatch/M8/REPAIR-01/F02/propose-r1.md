**`STATUS: propose`** — F02 三处修复已落地，尚不能收口。`amend` 与 `check` 共用判定时钟，`list` 传入候选块；升版会丢失已受理任务时须显式确认，成功后输出 `dropped=<ids>`，不重放任何 `task.*` 事件。

- 5 条必测用例全绿；定向及相邻测试共 133 条通过。`arch check` 无阻塞，`drawing.py` 为 1519 行，低于 1533 行上限。R2 独立评审无 P0/P1/P2。
- 真仓 `DRW-0024` 的 `list` 改前、改后均为 exit 0；假红由离线夹具复现并验证修复。`full` 仅在副本运行，改前、改后均无阻塞。
- **待授权**：在 `docs/DRAWING-CODES.md:339` 补新码契约行，并在 `tests/test_gate_liveness.py:2186` 为新增的人工确认项补齐断言与覆盖。两处均未越界修改。

原始红证据、验证结果和评审结论见 `dispatch/M8/REPAIR-01/F02/report.md:1`。