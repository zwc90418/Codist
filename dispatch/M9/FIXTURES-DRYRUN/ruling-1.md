# 裁定 R1：采纳 propose(repair)，扩写集加 `tests/test_ledger_query.py`

你报的第 9 条红是我漏列的——`test_ledger_query.py` 顶部 `from codist import ledger as ledger_cli`
触发 `test_layers` 的分层门禁。这条红来自 `DRW-0026/T03` 那次落地，是本单该一起清掉的。

## 授权

1. **写集新增**：`tests/test_ledger_query.py`。
2. **第 4 条允许修法**：照 `tests/test_ledger_busy.py:68` 的既有先例，把模块顶部的静态导入
   `from codist import ledger as ledger_cli` 换成进程内 `importlib.import_module("codist.ledger")`
   取模块引用（在使用处取，或模块级取一次但经由 `importlib`）。**不许**动 `tests/test_layers.py` 的门禁规则，
   **不许**改 `test_ledger_query.py` 里任何断言语义，只动这个导入方式与它的两处使用点（L253、L622）。
3. 其余 9 条按你已定位的方案修：夹具 `at` 不晚于注册时刻 + 处置列去掉命中 `open/TODO/待定/未处置` 的字样；
   两份测试文件去 BOM；`DISPLAY_REFERENCES` 精确登记 5 行 `current.jsonl` 引用。

## 口径更正：C-05 期望全绿，不是「剩 2 条」

你说得对——`EXPECTED_DEBT_TOTAL = 52` 已对齐、`test_review_debt*` 52 tests OK，所以这 10 条清完之后
全量套件应当直接 `OK (skipped=3)`。**C-05 判据改为：全绿**。如果清完仍剩失败，如实报 `partial` 并列出是哪几条，不要凑绿。

## 三条不变

- 门禁是权威，夹具向门禁看齐；`tests/test_layers.py`、`tests/support.py` 的门禁/常量一律不动（除非证明必须，且单列理由）。
- 不许 `@skip`、不许删用例、不许放宽断言。
- 施工期间不写 Git；P0/P1/P2 清零才写 `report.md`。

## 证据命令（在原 C-01..C-05 基础上把模块补全）

- C-01：`{python} -m unittest tests.test_artifact_closure tests.test_change_dependency_e2e` → 退出 0
- C-02：`{python} -m unittest tests.test_layers tests.test_plan_segments tests.test_ledger_query` → 退出 0
- C-03：`{python} -m unittest tests.test_code_capability_trace tests.test_capability_claim_binding` → 退出 0
- C-04：`{python} dispatch/M9/gates.py --milestone M8 --no-suite` → 13 条全 `exit=0`，末行 `ALL GREEN`
- C-05：`{python} -m unittest discover -s tests -t .` → **全绿**，贴出完整的 `Ran ... / OK (skipped=N)` 两行
