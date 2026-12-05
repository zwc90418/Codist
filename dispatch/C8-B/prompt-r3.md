# C8-B r3：把因签名变化而漏改的测试补齐

B r2 把 `run_checks` 等函数加了必填关键字 `known_codes`，但有一条既有测试没跟改，督导复跑红：

```
tests/test_run_debt.py:294 test_public_checks_reconcile_now_and_today (check='run_checks')
TypeError: run_checks() missing 1 required keyword-only argument: 'known_codes'
```

要求：
1. 全仓扫一遍本轮改了签名、且有必填新参数的函数（至少 `run_checks`、`check_wiring_negative_codes`、`audit_block`、`audit_drawing`、`review_channel` 的三个入口），把 `tests/` 里所有直接调用点补上参数（值取与相邻用例一致的合法集合）。
2. 不许把 `known_codes` 改成可选或给默认值来绕过（那会把 cli 依赖又拉回来）。
3. 复跑：`& $py -B -m unittest tests.test_run_debt tests.test_drawing_checks tests.test_drawing_audit tests.test_plan_report tests.test_m2_closure tests.test_artifact_closure tests.test_deliverable_trace tests.test_m5b_checks tests.test_drawing_selfproof tests.test_drawing_contract tests.test_multi_drawing tests.test_task_freeze tests.test_review_channel tests.test_code_registry -q` 必须全绿；`arch check` 不得新增 finding（现在 3 条 MODULE_UNMAPPED + 19 条 LAYER_IMPORT_INPUT 的「未归层」临时红由督导 rev21 关闭）。

只改测试；不碰 src（除非发现真 bug，那就报告 propose）。报告 `dispatch/C8-B/report-r3.md`，首行 `STATUS: done|blocked`，附复跑输出与 `git diff --stat`。
