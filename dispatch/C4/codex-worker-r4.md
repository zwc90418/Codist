C4-r4 已按授权范围完成。`ARCH-0001` rev20 仍是未签字、未注册的候选稿，下一步由督导独立复核。

- `arch check` 退出 `0`：无阻塞、19 条告警。加 `--placeholder` 退出 `2`，唯一阻塞是 `E_PLACEHOLDER_MISSING`。
- 指定 19 个测试模块共 **180 项通过**。49 个负例在 `check_file` 和 `register_file` 的阻塞码与告警一致，零事件、零快照。
- `CheckContext` 注入、独立 `drawing_task` 支路的时钟回退和真实源码越层检测仍明确挂账，未标为通过。

逐项判据见 [收据](F:/codist/dispatch/C4/receipt.md:1)，候选哈希、字节数和待办见 [交接报告](F:/codist/dispatch/C4/report-r4.md:1)。未改签字字段、账本、PRD、图纸或评审记录，未执行真实注册、重建或全量测试。