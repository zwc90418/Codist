已完成 **M9-DEBT-PIN-2**：将评审债常量从 **36 / 10** 同步更新为 **37 / 11**，两条验收命令均通过（`exit=0`），已落盘收据与报告。

### 改动摘要
- 仅修改 [tests/support.py](file:///F:/codist/tests/support.py#L25-L43)：
  - `EXPECTED_DEBT_TOTAL`: `36` → `37`
  - `EXPECTED_DEBT_OUTSTANDING`: 按 `review_debt.outstanding('.')` 真实顺序末尾新增 `("ARCH-0001", 37, "placeholder")`（共 11 项，保持精确相等断言）
  - 注释补注：本次 +1 来自 **ARCH rev37**（`supervisor_reconcile` 转正、`arch.registered` seq 434）

### 验收与落盘
- 验收输出：[02-debt-pin-37.out](file:///F:/codist/dispatch/M9/DEBT-PIN/run/02-debt-pin-37.out)（`sha256=2504894d9eb912301fae1d2c10445863d239e48f84773f1d31cfc0295e302fa1`）
  1. `py -X utf8 -m unittest tests.test_review_debt tests.test_review_debt_retro`：`exit=0`（`Ran 52 tests in 3.058s — OK`）
  2. `py -X utf8 -m codist.review_debt check`：`exit=0`（`评审债务清单可用：37 条，未清 11 条`、`补审绑定：verified 2 条、superseded 12 条、unconsumed 0 条`）
- 门禁日志：[gates.log](file:///F:/codist/dispatch/M9/DEBT-PIN-2/run/gates.log)
- 施工报告：[report.md](file:///F:/codist/dispatch/M9/DEBT-PIN-2/report.md)（`STATUS: done`）

未触碰 `src/**`、`reviews/**`、`arch/**`、账本，未跑全量套件，未执行 Git 写操作。
