STATUS: done

# M9-DEBT-PIN 施工报告

## 1. 结论摘要

已将两条真实仓库评审债断言的期望值从两处硬编码收口为 `tests/support.py` 中的一处模块级常量（`EXPECTED_DEBT_TOTAL` 与 `EXPECTED_DEBT_OUTSTANDING`），同步至 **ARCH rev36** 注册后的真实基线（总数 **36**，未清 **10**，末尾含 `("ARCH-0001", 36, "placeholder")`）。两条验收命令全部通过（`exit=0`）。

## 2. 常量定义位置与当前取值

- **定义位置**：`tests/support.py:29-41`（附维护说明注释于 `L21-L28`）
- **当前取值**：
  - `EXPECTED_DEBT_TOTAL: int = 36`
  - `EXPECTED_DEBT_OUTSTANDING: tuple[tuple[str, int, str], ...] = (`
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
    `)`
- **引用位置**（精确相等断言，断言强度不变，其中 `test_review_debt_retro.py` 还顺带从仅比对 `id` 收紧为完整 `(id, rev, status)` 有序元组 + 总数比对）：
  - `tests/test_review_debt.py:14-18, 60-67`（`test_real_debt_enumerates_every_drawing`）
  - `tests/test_review_debt_retro.py:1093-1113`（`test_historical_records_are_consumed_under_the_reviewed_semantics`）

## 3. 为什么这仍然是变更探测器

把期望值抽成 `tests/support.py` 的单处常量，改变的只是**同步维护点数量**（2 处 → 1 处），而不是断言语义：常量里仍然是写死的精确整数与精确有序 `(id, rev, status)` 元组，**不是**从 `reviews/REVIEW-DEBT.json` 自身动态读取或推导（避免同义反复），也没有放宽成 `>=` 或子集判断。只要真实仓库的 `REVIEW-DEBT.json` 发生任何未经确认的新增占位债、意外清账、状态漂移、revision 错配或顺序变动，两条用例仍会立即精确报警，强迫变更方在唯一真相点 `tests/support.py` 显式确认新的期望快照。

## 4. 验收结果（落盘 `dispatch/M9/DEBT-PIN/run/`）

命令调用由 shell 直接追加到 `dispatch/M9/DEBT-PIN/run/gates.log`：

```text
M9-DEBT-PIN | 2026-11-25T14:40:22+08:00 | py -X utf8 -m unittest tests.test_review_debt tests.test_review_debt_retro | exit=0 | out=run/01-unittest-review-debt.out | sha256=9518f7e7bbbebdc3f4ff0ad32ea1df1a6559d667292101c6998d6880ff2d19ff
M9-DEBT-PIN | 2026-11-25T14:40:27+08:00 | py -X utf8 -m codist.review_debt check | exit=0 | out=run/02-review-debt-check.out | sha256=f41d7adb3b4b0b1c7daf1cc81bfe0784d9dbe856f12e7de1c402cde17d15ca9a
```

1. `py -X utf8 -m unittest tests.test_review_debt tests.test_review_debt_retro`：`exit=0`，`Ran 52 tests in 4.083s — OK`（`dispatch/M9/DEBT-PIN/run/01-unittest-review-debt.out`）。
2. `py -X utf8 -m codist.review_debt check`：`exit=0`，输出 `评审债务清单可用：36 条，未清 10 条`、`补审绑定：verified 2 条、superseded 12 条、unconsumed 0 条`（`dispatch/M9/DEBT-PIN/run/02-review-debt-check.out`）。

## 5. 范围与禁区核对

- **本轮改动文件**：`tests/support.py`、`tests/test_review_debt.py`、`tests/test_review_debt_retro.py`，以及证据与报告 `dispatch/M9/DEBT-PIN/run/{01-unittest-review-debt.out, 02-review-debt-check.out, gates.log}` 与 `dispatch/M9/DEBT-PIN/report.md`。
- **未触碰**：`src/**`、`reviews/**`、`arch/**`、账本及本轮无关文件。
- **未执行**：未跑全量测试套件，未执行任何 Git 写操作。
