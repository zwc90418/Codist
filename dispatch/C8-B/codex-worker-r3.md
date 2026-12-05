已在 [test_run_debt.py](F:/codist/tests/test_run_debt.py:290) 为 `run_checks` 补上传入的 `KNOWN_REJECT_CODES`。核查了 7 个签名变更的入口和 57 处直接调用，未发现其他漏传点。本轮仅修改测试和回执。

指定的 372 项测试全部通过。`arch check` 前后 28 条 finding 逐项一致，新增 0 条。当前基线实测有 3 条 `MODULE_UNMAPPED` 和 18 条 `LAYER_IMPORT_INPUT`。

[report-r3.md](F:/codist/dispatch/C8-B/report-r3.md:1) 记录了复跑输出和 `git diff --stat`。独立评审进程因权限错误未能启动，未产出评审结果。