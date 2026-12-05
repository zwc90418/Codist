# DRW-0023 rev4 / T05：第六轮独立复审

遵守同目录 `review-task-r5.md` 的只读约束、JSON 输出格式和审阅范围。以 `ruling.md`、`ruling-2.md` 为准。不要运行测试、写工作区或写 Git。

按 `review-r5.json` 逐条验证：`ledger_view._dispatch_identity` 现在由轮次/失败摘要与派发关联评审共享，后者只用当前评审事件之前已落账的请求和收尾，测试覆盖冲突、迟到的补证以及在补证之后才发出的评审。不可解析 target 的旧 worker 派发也要在 L2 按 seq 报告，不能算作轮次或失败摘要；测试覆盖 `target="offline"` 的真实账本请求和收尾。此次最终差异不含 `dispatch.py`，生产端与已有事件写入语义均未改。

最终验收证据为 `r6-evidence.out`，原始 C-01 为 `C-01.out`。复核 CLI 真实两层、空 L2 零字节、L1 实测上限、架构门禁仅比基线新增 ledger_view 的计划模块告警。仍须独立判断是否有 P0/P1/P2 才给最终 pass/fail。
