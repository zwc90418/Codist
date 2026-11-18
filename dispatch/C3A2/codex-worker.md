C3A2 已完成。[回执](F:/codist/dispatch/C3A/report.md:34) 已追加复跑结果，`STATUS` 已改为 `done`。

两处断言现在要求零 `E_*`，并按告警码、路径和条数核对 T05、T07 依赖 T01 的两条既有告警。CLI 退出码为 `0` 和无 `Traceback` 的断言保持不变。

- `tests.test_cli_exit`：Ran 8，`OK`
- `tests.test_decision_record`：Ran 23，`OK`
- `tests.test_m5b_checks`：Ran 58，`OK`

只改了两个测试文件和回执，另存三份运行日志；未动生产代码或 `docs/TODO.md`，未写 Git，未跑全量。