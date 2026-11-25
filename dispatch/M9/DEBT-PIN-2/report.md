STATUS: done

# M9-DEBT-PIN-2 施工报告

## 1. 结论摘要

已将 `tests/support.py` 中的评审债期望常量从 **36 / 10** 同步更新至 **37 / 11**，对应 **ARCH rev37**（`supervisor_reconcile` 转正、`arch.registered` seq 434）新增的 `("ARCH-0001", 37, "placeholder")` 占位债。两条验收命令均已通过（`exit=0`），输出已落盘至 `dispatch/M9/DEBT-PIN/run/02-debt-pin-37.out`。

## 2. 改动详情（仅改 `tests/support.py`）

- **定义位置**：`tests/support.py:25-43`
- **常量更新**（按 `review_debt.outstanding('.')` 真实顺序逐项核对，保持精确相等断言，不改宽、不自推导）：
  - `EXPECTED_DEBT_TOTAL: int = 37`（原 `36`）
  - `EXPECTED_DEBT_OUTSTANDING`（11 项有序元组，末尾新增第 11 项）：
    1. `("DRW-0023", 9, "placeholder")`
    2. `("DRW-0024", 1, "placeholder")`
    3. `("PRD-0001", 38, "placeholder")`
    4. `("ARCH-0001", 32, "placeholder")`
    5. `("PRD-0001", 39, "placeholder")`
    6. `("ARCH-0001", 33, "placeholder")`
    7. `("ARCH-0001", 34, "placeholder")`
    8. `("DRW-0025", 1, "placeholder")`
    9. `("ARCH-0001", 35, "placeholder")`
    10. `("ARCH-0001", 36, "placeholder")`
    11. `("ARCH-0001", 37, "placeholder")`
- **注释同步**：`tests/support.py:25-28` 更新为「未清 11 条」，并补注「这次 +1 来自 ARCH rev37（supervisor_reconcile 转正、arch.registered seq 434）」。

## 3. 验收结果

落盘文件：`dispatch/M9/DEBT-PIN/run/02-debt-pin-37.out`（`sha256=2504894d9eb912301fae1d2c10445863d239e48f84773f1d31cfc0295e302fa1`），门禁记录追加于 `dispatch/M9/DEBT-PIN-2/run/gates.log`：

```text
M9-DEBT-PIN-2 | 2026-11-25T16:40:18+08:00 | py -X utf8 -m unittest tests.test_review_debt tests.test_review_debt_retro && py -X utf8 -m codist.review_debt check | exit=0 | out=dispatch/M9/DEBT-PIN/run/02-debt-pin-37.out | sha256=2504894d9eb912301fae1d2c10445863d239e48f84773f1d31cfc0295e302fa1
```

1. `py -X utf8 -m unittest tests.test_review_debt tests.test_review_debt_retro`：`exit=0`（`Ran 52 tests in 3.058s — OK`）。
2. `py -X utf8 -m codist.review_debt check`：`exit=0`（`评审债务清单可用：37 条，未清 11 条`；`补审绑定：verified 2 条、superseded 12 条、unconsumed 0 条`）。

## 4. 范围与禁区核对

- **代码改动**：仅 `tests/support.py`。
- **证据与报告**：`dispatch/M9/DEBT-PIN/run/02-debt-pin-37.out`、`dispatch/M9/DEBT-PIN-2/run/gates.log`、`dispatch/M9/DEBT-PIN-2/report.md`。
- **未触碰**：`src/**`、`reviews/**`、`arch/**`、账本；未跑全量套件，未做 Git 写操作。
