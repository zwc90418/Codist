DRW-0058/T03 的 P1 已修复。前报选择以当前派发的 `dispatch.requested.seq` 为截点，候选报告仍须来自有 `started` 或 `ended` 记录的派发。新增测试确认 B 在 `started` 前后均选 A，路径、报告 SHA-256、派发 ID 和轮次逐字段一致。

四条指定命令均退出 0。将截点在内存中改回 `order.get(dispatch_id)` 后，新增断言按预期失败，复现了启动前选 C、启动后选 A。

修复与验证已写入 [report-r2.md](/F:/codist/dispatch/DRW-0058/T03/report-r2.md)，结尾为 `STATUS: done`。r2 独立复评尚未完成。