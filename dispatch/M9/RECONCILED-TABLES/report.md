STATUS: done

# M9-RECONCILED-TABLES 报告：把 `dispatch.reconciled` 与对账直读登记进四张事件闭集/白名单测试表

## 1. 结论

已按 T03 连带要求，将 `dispatch.reconciled`（`{dispatch_id, reason}`，`reason == "supervisor_interrupted"`，REQ-172 加性闭集）与 `src/codist/supervisor_loop.py` 对账只读路径登记进四张显式 ratchet / 白名单测试表。两条验收命令全部通过（`exit=0`），原始输出已落盘至 `dispatch/M9/RECONCILED-TABLES/run/`。

## 2. 改动明细

| # | 文件 | 修改位置 | 改动说明 |
|---|---|---|---|
| 1 | `tests/test_arch_schema_versions.py` | `L144-L159`（`PayloadCompatTest.test_event_closed_set_is_unchanged`） | 显式 ratchet `len(EVENT_TYPES)` 由 `43` 更新为 `44`；新增 `self.assertIn("dispatch.reconciled", EVENT_TYPES)`；注释补充「M9/T03 新增 dispatch.reconciled（REQ-172 的加性闭集）」。 |
| 2 | `tests/test_ledger_core_closure.py` | `L152-L168`（`MilestoneClosedContractTest.test_only_milestone_closed_was_added_to_the_legacy_set`） | 在差集字面量 `set(EVENT_TYPES) - {...}` 中与 `dispatch.started` / `dispatch.deferred` 并列加入 `"dispatch.reconciled"`，使差集仍精确等于 31 类 `LEGACY_EVENT_TYPES`；注释补充来源说明。 |
| 3 | `tests/test_event_payload_shapes.py` | `L178-L181`（`GOOD` 正向样例表） | 紧随 `"dispatch.ended"` 新增 `"dispatch.reconciled": {"dispatch_id": "D-0001", "reason": "supervisor_interrupted"}`（仅含 `SHAPES["dispatch.reconciled"]` 声明的两个必填字段）；缺必填键、未知键、类型错与非对象负例均自动覆盖并通过。 |
| 4 | `tests/test_plan_segments.py` | `L28-L29`（`DIRECT_ACCESS_ALLOWLIST`） | 在 `DIRECT_ACCESS_ALLOWLIST` 登记 `"src/codist/supervisor_loop.py"`，并附理由注释「T03 的对账读账本段以定位在途 dispatch.started；只读，不写账本。」；未改动 `DISPLAY_REFERENCES` 与扫描断言。 |

## 3. 验收结果

| # | 命令 | 结果 | 退出码 | 证据文件 |
|---|---|---|---:|---|
| 1 | `py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure tests.test_event_payload_shapes tests.test_plan_segments` | `Ran 53 tests in 2.204s` — `OK` | `0` | `dispatch/M9/RECONCILED-TABLES/run/01-closed-set-tables.out` |
| 2 | `py -X utf8 -m unittest tests.test_supervisor_loop tests.test_ledger tests.test_ledger_core` | `Ran 37 tests in 5.075s` — `OK` | `0` | `dispatch/M9/RECONCILED-TABLES/run/02-supervisor-and-ledger.out` |

## 4. 纪律核对

- **写范围**：仅修改 preflight 指定的 4 个测试文件（`tests/test_arch_schema_versions.py`、`tests/test_ledger_core_closure.py`、`tests/test_event_payload_shapes.py`、`tests/test_plan_segments.py`），并写入验收输出 `dispatch/M9/RECONCILED-TABLES/run/01-closed-set-tables.out`、`02-supervisor-and-ledger.out` 与本报告 `dispatch/M9/RECONCILED-TABLES/report.md`。
- **禁区核对**：未触碰 `src/**`、`arch/**`、`reviews/**`，未跑全量测试套件，未执行任何 Git 写操作，未写账本。
