# DRW-0049 / T01 第八轮回执

**通过：八笔真实额度均过形状表；外部自报 `measured_from=1` 落盘为实测 400。四组测试共 131 项通过，生产 ARCH 检查退出 0。**

## 修复与回归

- `ratchet.allocated` 的 `measured_from` 仍为可选字段，读写两种形状校验都接受非负整数，拒绝负数、布尔、浮点、字符串和 `null`。未改其他字段或契约。
- 当前分支的实测覆盖在 `Ledger.append` 持锁调用的 `_approve_ratchet`，不在 `prepare_append_payload`。保留原有覆盖，先实测再用账本值替换调用方值，随后才批准和写盘。新的离线用例用另一个账本实例核链回读，确认只有 `measured_from` 从 1 变成 400；源码缺失时即使自报值与 `from` 相同仍拒写。
- 修前用原 `HistoricalEventsTest.test_all_real_events_pass_the_shape_table_one_by_one` 复现八条拒绝（seq 1418–1421、1424–1427）；修后该测试及新增的实测额度真实流水用例均通过。原全流水用例未改。`from == 实测`、`limit`、意图匹配、信封身份和占用口径保持不变。

## 验证

| 命令 | 结果 |
| --- | --- |
| `py -X utf8 -m unittest tests.test_event_payload_shapes` | 22 项通过，退出 0；含真实流水逐条验证及 `ledger verify --full` |
| `py -X utf8 -m unittest tests.test_m10_ratchet_engine` | 31 项通过，退出 0；含落盘覆盖和缺源码反例 |
| `py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure` | 24 项通过，退出 0 |
| `py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor` | 54 项通过，退出 0 |
| `py -X utf8 -m codist.arch check arch/ARCH-0001.md --json` | 退出 0，`findings: []`；仅 `W_ARCH_BUDGET_UNCALIBRATED` 警告 |

行数（实测/上限）：`ledger_core` 1039/1052、`ledger_shapes` 578/592、`ledger_store` 520/534、`arch_headroom` 191/400、`arch_ratchet` 328/400。Python `splitlines()` 与 PowerShell 复算一致。

验证会话内 `py` 指向 Python 3.12.9，`PYTHONPATH=src`。`ledger/` 与 `arch/` 的 152 个文件验证前后 SHA-256 一致；未写生产账本、未改 `arch/`、未跑 `scripts/review.py`、未启用宿主 Goal；未暂存或提交。
