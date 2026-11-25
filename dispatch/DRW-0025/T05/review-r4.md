**结论：`fail`。R3 的 P1-1 未关闭，P1-2 已关闭。**

**P1-1｜未关闭：缺少一方记录，red 门禁仍可放行。** `src/codist/supervisor_wake.py:60` 将报告和日志的匹配行合并，`src/codist/supervisor_wake.py:86` 只要求合并结果非空。例如，保留有效的 `.out`、报告行和收据，仅缺该门禁的 `gates.log` 行，其余值、哈希和时间均正确，red 校验仍会通过。收据条目缺失时，调用方也会传入 `None` 并跳过收据比对（`src/codist/supervisor_wake.py:328`）。这不是裁定要求的三方一致。

退出码反例已逐项核对：`.out` 写 `0`、全记录写 `0`、`.out` 写 `2` 而记录写 `1`、缺少 `actual_exit`，均有用例断言 `red_evidence_missing` 且不产生完成或验收事件（`tests/test_supervisor_wake.py:325`）。**重复字段没有反例用例**，实现也只统计能解析为整数的行：两行合法整数会拒收，但头部同时出现 `actual_exit: 1` 和 `actual_exit: invalid` 时，第二行被忽略，仍可能放行（`src/codist/supervisor_wake.py:54`）。

**P1-2｜已关闭。** `proposal.decided` 按 `proposal_id` 从已校验账本回查 `proposal.raised`；`grant.issued` 按自身 `task` 判归属（`src/codist/supervisor_wake.py:45`、`src/codist/supervisor_wake.py:355`）。两条反例都有结果断言：本任务裁决触发暂停且不推进（`tests/test_supervisor_wake.py:388`）；同图纸其他任务获授权后仍推进至 `accept`，且不产生唤醒包（`tests/test_supervisor_wake.py:357`）。

已只读核对 35–38 号证据，四份文件的 SHA-256 均与处置报告和 `gates.log` 一致。本轮未运行测试、未改文件、未写账本。

```json
{"verdict":"fail","p0":0,"p1":1,"p2":0,"p3":0}
```