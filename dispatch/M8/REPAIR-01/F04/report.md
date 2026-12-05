**F04 完成**，回执已写入 `dispatch/M8/REPAIR-01/F04/report.md:1`，末行是 `STATUS: done`。

- 交付物和入口的 `consumes` 现在与 `wiring` 共用层方向判定；无法解析的端点跳过，既有 `wiring` 诊断逐字不变。
- 11 项定向测试和 105 项组合回归通过；架构检查无阻塞错误。第三轮只读评审 P0/P1/P2 均为 0。
- DRW-0024 rev1 快照检出两条 `E_LAYER_VIOLATION`：`/tasks/1/deliverables/0/consumes/0`、`/tasks/1/deliverables/1/consumes/0`。当前 rev2 无层违规；只读 `--stage list` 仍因既有 `E_DRY_RUN_OPEN` 退出 2。

按 SPEC 未运行 `--stage full`，未修改图纸或账本，未暂存或提交。