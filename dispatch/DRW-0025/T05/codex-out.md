**T05 已按硬规矩停手。** 已在 `dispatch/DRW-0025/T05/blocked.md:1` 记录 `STATUS: blocked` 和 `PROPOSE: repair`。

- **AC-200/c1**：离线探针确认，真实 worker 会发出 `ready_to_accept`，但 `report_path=null`，且没有 `dispatch.*` 事件。现有信封无法绑定提交门收据与同轮 `@2` 报告，不能自动验收。
- **AC-200/c4**：现有进程树接口只支持启动时设定固定超时，不支持运行中按静默状态安全回收并切组。

请督导授权修改相关生产者接口，或先派前置 repair。未改代码、测试、Git 或仓库账本；未把离线探针冒充 C-01 红测，也未写 `STATUS: done` 报告。