<!-- preflight: task=M9-RECONCILED-TABLES drawing=- stage=build write=tests/test_arch_schema_versions.py,tests/test_ledger_core_closure.py,tests/test_event_payload_shapes.py,tests/test_plan_segments.py -->

# T03 连带：把 `dispatch.reconciled` 登记进四张「事件闭集」测试表

T03 已实现 `dispatch.reconciled`（`src/codist/ledger_core.py` + `ledger_shapes.py`，README 口径：
`{dispatch_id, reason}`，`reason` 只允许 `"supervisor_interrupted"`，角色 `supervisor`）。
于是四张**显式 ratchet 表**按设计转红，必须同轮登记（**这是设计要求的动作，不是放松断言**）：

## 1. `tests/test_arch_schema_versions.py:148`

`self.assertEqual(len(EVENT_TYPES), 43)` → **44**；在下面那串 `assertIn` 里加一行
`self.assertIn("dispatch.reconciled", EVENT_TYPES)`；注释补一句「M9/T03 新增 dispatch.reconciled（REQ-172 的加性闭集）」。

## 2. `tests/test_ledger_core_closure.py`（断言 6 的差集）

把 `"dispatch.reconciled"` 加进 `set(EVENT_TYPES) - {…}` 那个集合字面量（与 `dispatch.started`/`dispatch.deferred` 并列），
使差集仍等于 `LEGACY_EVENT_TYPES`；注释里补一句来源。

## 3. `tests/test_event_payload_shapes.py`（4 个 ERROR + 1 个 FAIL 都出在这里）

该文件按 `SHAPES` 的每个类型要求一条**正向样例**。照 `"dispatch.ended"`（第 169 行附近）的写法，
新增 `"dispatch.reconciled"` 的正向样例；字段取
`dispatch_id`（字符串，例如 `"D-0001"`）与 `reason`（`"supervisor_interrupted"`），
**不要**带 `dispatch.ended` 才有的字段。注意该文件还有「未知键必须拒」「缺必填必须拒」「类型错必须拒」
三个用例会遍历所有类型——补样例后它们应当自然变绿；若某条仍红，说明你在 `ledger_shapes.py` 之外多加了字段，
先核对再改测试。

## 4. `tests/test_plan_segments.py`

`src/codist/supervisor_loop.py:328` 直读了 `ledger/current.jsonl`（对账要按段定位在途派发）。
在 `DIRECT_ACCESS_ALLOWLIST` 里加 `"src/codist/supervisor_loop.py"`，并写一行理由：
「T03 的对账读账本段以定位在途 dispatch.started；只读，不写账本」。**不要**去改生产代码绕开它。

## 验收（落盘 `dispatch/M9/RECONCILED-TABLES/run/`）

```
py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure tests.test_event_payload_shapes tests.test_plan_segments
py -X utf8 -m unittest tests.test_supervisor_loop tests.test_ledger tests.test_ledger_core
```

两条 `exit=0`。不碰 `src/**`、`arch/**`、`reviews/**`，不跑全量套件，不写 Git/账本。落 `report.md`（`STATUS: done`）。
