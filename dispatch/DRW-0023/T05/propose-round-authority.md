# DRW-0023 / T05：propose(repair)

**暂停：AC-190/c3 提供方的自审字段没有裁定要求的账本来源。**

- `ruling.md:5` 要求尝试轮次、自审上限、当前自审轮次一律按 `task_id` 从账本派生；第 3 条只授权给派工事件增加可选 `task_id` 和增加只读辅助。`dispatch.requested` / `dispatch.ended` 均不记录上限或自审轮次，`task.rejected` 也未注册。任务归属或 `dispatch.ended` 计数能够回答尝试轮次，但不能回答自审上限。当前 `config_digest` 是摘要，不是可读取的上限值。
- `REQ-167` 将有效上限交给 `agents.json`；现有 `ledger.py:45` 从 `agents_config.resolve` 取上限，当前自审轮次来自调用方。离线复现（退出 0）：同一临时账本、同一 `now`，仅改变调用参数，L1 分别输出 `limit=3, round=1` 和 `limit=4, round=2`；前后 `verified_events()` 完全相同。可选 `task_id` 无法补出缺失值。
- **请裁定**：上限是否继续以 `REQ-167` 的有效配置为准？当前自审轮次是否明确等于该任务的 `dispatch.ended` 计数，还是独立的自审事实？若坚持两项都从账本派生，请点名权威事件字段、生产方和旧记录缺值口径；如需生产端写入，先给范围授权。

不以图纸 revision 替代任务键，不更改判据或写路径。既有 C-01 真红和 `byte-audit.out`（L1：587 / 515 / 518 字节）原样保留，仅为上一状态的证据。未写通过回执；`review-r4.json` 仍为最近一次评审，结论 `fail`。
