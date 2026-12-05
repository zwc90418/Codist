已完成 **M9-RECONCILED-TABLES**：将 `dispatch.reconciled`（REQ-172 加性闭集）与 `src/codist/supervisor_loop.py` 对账只读路径登记进四张测试表，两条验收命令均 `exit=0`，报告与原始输出已落盘。

### 改动清单

| 文件 | 变更 |
|---|---|
| [test_arch_schema_versions.py](file:///F:/codist/tests/test_arch_schema_versions.py#L144-L160) | `len(EVENT_TYPES)` ratchet `43 → 44`；新增 `assertIn("dispatch.reconciled", EVENT_TYPES)` 并补注释 |
| [test_ledger_core_closure.py](file:///F:/codist/tests/test_ledger_core_closure.py#L152-L168) | 差集字面量并列加入 `"dispatch.reconciled"` 并补来源注释，保持差集等于 `LEGACY_EVENT_TYPES` |
| [test_event_payload_shapes.py](file:///F:/codist/tests/test_event_payload_shapes.py#L178-L181) | `GOOD` 表新增 `"dispatch.reconciled": {"dispatch_id": "D-0001", "reason": "supervisor_interrupted"}` |
| [test_plan_segments.py](file:///F:/codist/tests/test_plan_segments.py#L28-L29) | `DIRECT_ACCESS_ALLOWLIST` 登记 `"src/codist/supervisor_loop.py"` 并附只读对账理由注释 |

### 验收与回执

| 命令 | 结果 | 退出码 | 证据 |
|---|---|---:|---|
| `py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure tests.test_event_payload_shapes tests.test_plan_segments` | `Ran 53 tests in 2.204s` — `OK` | `0` | [01-closed-set-tables.out](file:///F:/codist/dispatch/M9/RECONCILED-TABLES/run/01-closed-set-tables.out) |
| `py -X utf8 -m unittest tests.test_supervisor_loop tests.test_ledger tests.test_ledger_core` | `Ran 37 tests in 5.075s` — `OK` | `0` | [02-supervisor-and-ledger.out](file:///F:/codist/dispatch/M9/RECONCILED-TABLES/run/02-supervisor-and-ledger.out) |

- 报告：[report.md](file:///F:/codist/dispatch/M9/RECONCILED-TABLES/report.md)（`STATUS: done`）
- 纪律：未触碰 `src/**`、`arch/**`、`reviews/**`，未跑全量套件，未写 Git/账本。
