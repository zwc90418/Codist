已完成评审债计数断言收口，两条验收命令均通过（`exit=0`），报告已落盘至 [report.md](file:///F:/codist/dispatch/M9/DEBT-PIN/report.md)（`STATUS: done`）。

### 改动与常量位置

- **单处常量定义**：[support.py](file:///F:/codist/tests/support.py#L21-L41)
  - `EXPECTED_DEBT_TOTAL = 36`
  - `EXPECTED_DEBT_OUTSTANDING`（10 项精确有序元组，末尾含 `("ARCH-0001", 36, "placeholder")`）
- **两处引用（保持精确相等断言）**：
  - [test_review_debt.py](file:///F:/codist/tests/test_review_debt.py#L60-L67)：`test_real_debt_enumerates_every_drawing` 改为比对 `EXPECTED_DEBT_TOTAL` 与 `EXPECTED_DEBT_OUTSTANDING`。
  - [test_review_debt_retro.py](file:///F:/codist/tests/test_review_debt_retro.py#L1106-L1113)：`test_historical_records_are_consumed_under_the_reviewed_semantics` 改为比对 `EXPECTED_DEBT_TOTAL` 与完整 `(id, rev, status)` 有序元组 `EXPECTED_DEBT_OUTSTANDING`。

### 为什么这仍然是变更探测器

本次仅将重复维护点从 2 处收成 1 处，未弱化任何断言：常量仍写死精确总数与精确有序 `(id, rev, status)` 元组，不从 `REVIEW-DEBT.json` 自身推导，也不改用 `>=` 或子集匹配。只要 `reviews/REVIEW-DEBT.json` 出现未预期的新增/清账/状态漂移/顺序变动，测试仍会立即报警，要求在 `tests/support.py` 显式确认新快照。

### 验收落盘

- [gates.log](file:///F:/codist/dispatch/M9/DEBT-PIN/run/gates.log)
- [01-unittest-review-debt.out](file:///F:/codist/dispatch/M9/DEBT-PIN/run/01-unittest-review-debt.out)：`Ran 52 tests in 4.083s — OK`（`exit=0`）
- [02-review-debt-check.out](file:///F:/codist/dispatch/M9/DEBT-PIN/run/02-review-debt-check.out)：`评审债务清单可用：36 条，未清 10 条`（`exit=0`）

未触碰 `src/**`、`reviews/**`、`arch/**` 及账本，未跑全量套件，未执行 Git 写操作。
