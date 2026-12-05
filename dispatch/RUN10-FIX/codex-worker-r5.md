RUN10-FIX r5 完成。仅更新了 `tests/test_next_stage.py:244` 中的一个测试：M7 收口后，真实根进入 M8 出图阶段，尚无已注册图纸或可派工任务。

默认 `--json` 的 `blocked_by` 精确断言为单条账本阻塞；`--preflight` 实际列出三条缺口，测试单独核对其“写 M8 的第一张图纸”动作。未改生产行为。

- 阶段测试：13 项通过；Teaching：8 项，`OK (skipped=1)`。两组退出码均为 0。
- 报告与命令证据见 `dispatch/RUN10-FIX/report-r5.md:1`、`dispatch/RUN10-FIX/receipt-r5.md:1`。未跑全量、未写 Git、未嵌套 Codex。