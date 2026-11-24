# M9-FIX-A1 施工收据（Receipt）

- 任务：`M9-FIX-A1`（修 3 处「新事件名 `supervisor.handover` 后遗症」测试，只改 3 个测试文件，不碰 `src/`）
- 评审方式：按本轮合同要求，未运行 `codex exec`、未跑全量测试套件、未执行 Git 写操作。

## 改动清单（file:line）

| 文件 | 测试方法 | 变更摘要 | 行号定位 |
|---|---|---|---|
| `tests/test_prd_consistency.py` | `RequirementRefsTest.test_unknown_event_name_is_reported` | 未知事件名 fixture 由 `` 派工前写 `supervisor.handover`。 `` 改为 `` 派工前写 `supervisor.improvised`。 ``；`assertIn("E_REQ_REF_UNKNOWN", ...)` 断言不动 | L32-L34 |
| `tests/test_prd_consistency.py` | `RequirementRefsTest.test_known_event_name_passes` | 保留原有 `prd.registered` 正向断言，额外补一条 `supervisor.handover` 正向样本断言（期望 `E_REQ_REF_UNKNOWN` 为空） | L36-L40 |
| `tests/test_prd_register.py` | `RegisterTest.test_register_surfaces_requirement_warnings` | 未知事件名 fixture 由 `` 派工前写 `supervisor.handover`。 `` 改为 `` 派工前写 `supervisor.improvised`。 ``；`assertTrue` / `assertIn("E_REQ_REF_UNKNOWN", ...)` 断言不动 | L82 |
| `tests/test_ledger_handover_event.py` | 模块导入与 `SupervisorHandoverEventTest.test_valid_payload_appends_and_passes_ledger_verify_full` | 删除 `from codist import ledger as ledger_cli` 及不再使用的 `contextlib`、`io` 导入，更新模块 docstring；保留全部三条测试方法，改用 `store.verify()`、`ledger_store.verify(root)`、`store.verified_events()`、`ledger_core.verify_events()`、`envelope_report()`、`payload_report()` 执行等价全量链与形状校验 | L1-L29, L77-L85 |

## 门禁与测试日志（`dispatch/M9/FIX-A1/gates.log`）

| 序号 | 命令 | Exit | 原始输出文件 | SHA-256 |
|---|---|---:|---|---|
| 01 | `py -X utf8 -m unittest tests.test_prd_consistency -v` | 0 | `run/01-unittest-prd-consistency.out` | `93f370b8abec7e995bd2a44f5682798b957244bfc8f357c55ea2ef4587ed9506` |
| 02 | `py -X utf8 -m unittest tests.test_prd_register -v` | 0 | `run/02-unittest-prd-register.out` | `201120034ae24edf71bcb1c7f95e46b6cc3a558ea505aba2d21d0ec55b2cf702` |
| 03 | `py -X utf8 -m unittest tests.test_ledger_handover_event -v` | 0 | `run/03-unittest-ledger-handover-event.out` | `c62efe41ce235947c008b9c32593defc3dd7af39a6e82e27f712f838a345f030` |
| 04 | `py -X utf8 -m unittest tests.test_layers -v` | 0 | `run/04-unittest-layers.out` | `8a47f5ef6e2b7c735520721d48166214247b16bb757cd9a7a6afc5a63913c0f0` |
| 05 | `py -X utf8 -m unittest tests.test_baseline_gate -v` | 0 | `run/05-unittest-baseline-gate.out` | `4b184ce7ff9ced3245c1c3b0e5ce3d08aac43c8eb26d58cfac9e8b6ba80913db` |

## 禁区与纪律自检

- 未触碰 `src/codist/`、其余测试文件、`prd/`、`arch/`、`docs/`、`ledger/`、`reviews/`、`reqdiscuss/` 及只读文件 `dispatch/M9/FIX-A1/prompt.md`。
- 未删测试、未加 `skip`/`expectedFailure`、未放宽任何断言。
- 未跑全量测试套件；未运行 `codex exec`；未执行任何 Git 写操作。
- `gates.log` 全部 5 条记录均由测试执行脚本直接追加落盘，未手工改写。
