已完成：`tests/test_supervisor_loop.py` 已登记进 `DIRECT_ACCESS_ALLOWLIST`，两条验收测试均通过（`exit=0`），证据与报告已落盘。

### 改动与产物

- **代码改动**：[test_plan_segments.py](file:///F:/codist/tests/test_plan_segments.py#L43-L44) 在 `DIRECT_ACCESS_ALLOWLIST` 中（`"tests/test_prd_register.py"` 与 `"tests/test_watermark.py"` 之间）新增理由注释与 `"tests/test_supervisor_loop.py"`；未动 `DISPLAY_REFERENCES`、扫描范围及断言。
- **验收输出**：[01-plan-segments.out](file:///F:/codist/dispatch/M9/ALLOWLIST/run/01-plan-segments.out)
- **回执报告**：[report.md](file:///F:/codist/dispatch/M9/ALLOWLIST/report.md)（`STATUS: done`）

### 验收结果

| 命令 | 结果 | 退出码 |
|---|---|---:|
| `py -X utf8 -m unittest tests.test_plan_segments` | `Ran 11 tests in 2.069s` — `OK` | `0` |
| `py -X utf8 -m unittest tests.test_supervisor_loop` | `Ran 4 tests in 1.589s` — `OK` | `0` |

未碰 `src/**`、未跑全量测试套件、未写 Git/账本。
