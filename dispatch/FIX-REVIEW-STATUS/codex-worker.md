已完成。`run-baseline@2` 现在能区分评审完成、尝试但无有效报告、未运行；旧记录缺省仍按 `completed` 处理。后两种状态不代表零缺陷，`p0/p1=0` 的约束不变。

三条指定验证均退出 `0`，五条要求的断言均通过。真实 M7 仍为 `ok:true`、零缺口；历史证据摘要不一致的提示已记入收据。

报告与证据见 `dispatch/FIX-REVIEW-STATUS/report.md:1` 和 `dispatch/FIX-REVIEW-STATUS/receipt.md:1`。未发起评审，等 astra 复审。