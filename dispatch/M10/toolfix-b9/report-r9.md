# b9-r9 · 增量复审三项修复

## 修复与反例

- **P1 N5** 图纸注册按 `tx.moment.date()` 判 RUN-DEBT 到期，只读检查仍可注入 `today`。[drawing.py:404](../../../src/codist/drawing.py#L404)
- **P2 N3** 缺少 `current.jsonl` 时，只忽略名为 `.lock` 的普通、非符号链接文件。带残留的 `.lock/` 实测返回 `E_SEGMENT_TAMPERED`。当前 Windows 会话创建真实符号链接时返回 `WinError 1314`，已用普通文件实测对照，并通过模拟其符号链接属性验证同一拒绝分支。[ratchet_inputs.py:55](../../../src/codist/ratchet_inputs.py#L55) · [test_ledger.py:36](../../../tests/test_ledger.py#L36)
- **P2 N4** `milestones confirm` 将缺参保留为 `None`，显式 `--now ""` 原样交给影响面门。两种输入均退 `2` 并报 `E_MS_ARCH_HOLD`，分别给出未注入和空串格式错误的诊断。测试比对了拒绝前后的文件字节。[milestones.py:728](../../../src/codist/milestones.py#L728) · [milestones.py:805](../../../src/codist/milestones.py#L805) · [test_milestones_confirm.py:339](../../../tests/test_milestones_confirm.py#L339)

RUN-DEBT 回归用例注入 `2026-11-18`，债务到期日为 `2026-11-19`，锁内时点固定为 `2026-11-20T12:00:00+00:00`。只读检查退 `0`，注册退 `2` 并报告 `E_RUN_DEBT_EXPIRED/block`。拒绝前后的账本事件数相同，账本文件、图纸文件与 `drawings/REGISTRY.json` 字节相同。[test_drawing_contract.py:419](../../../tests/test_drawing_contract.py#L419)

三条新用例在修复前均复现。修复后单独在 Python 进程内把注册判定日改回调用方 `today`，真实注册入口再次误退 `0`，输出 `[]`，回归用例在 `0 != 2` 处失败。旧测试的日期断言已按本轮合同更新，分别核对只读判定日、锁内判定日和入账事件时点。机器块直接校验仍覆盖冲突时钟的错误诊断。[test_registration_transaction.py:124](../../../tests/test_registration_transaction.py#L124) · [test_run_debt.py:276](../../../tests/test_run_debt.py#L276)

## 验证

| 命令 | 实际结果 |
|---|---|
| `python -X utf8 -m unittest tests.test_drawing_contract tests.test_check_registry tests.test_change_dependency_e2e tests.test_baseline_gate` | 61 例通过，退出 0 |
| `python -X utf8 -m unittest tests.test_audit_impact_grant_gate tests.test_audit_impact_channel tests.test_milestones_confirm tests.test_milestones` | 56 例通过，退出 0 |
| `python -X utf8 -m unittest tests.test_registration_transaction tests.test_registration_r4 tests.test_drawing_codes_have_fix tests.test_arch_v4_gates` | 62 例通过，退出 0 |
| `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` | 退出 0，报告 `W_ARCH_PLANNED_MATERIALIZED` 和 `W_ARCH_BUDGET_UNCALIBRATED` |
| `python -X utf8 -m codist.drawing check drawings/DRW-0056.md --stage full --root .` | `pass`，退出 0 |
| `git diff --check` | 退出 0，报告既有工作区文件的 CRLF 转换提示 |

另跑 `tests.test_ledger`、`tests.test_ledger_recover`、`tests.test_ledger_split` 共 61 例，以及 `tests.test_run_debt` 和新增的注册用例共 22 例，全部通过。

前后 SHA-256 一致的受保护文件为 `docs/DRAWING-CODES.md`、`tests/test_registration_r4.py`、两份 `tests/test_audit_impact_*.py` 和 `tests/test_arch_v4_gates.py`。Git 操作均为只读。

STATUS: done
