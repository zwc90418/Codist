**T06 已按 rev8 完成。AC-191 c1、c2 和 W-07 全部通过。** 第 10 轮独立自评审 `pass`，P0/P1/P2 均为 0。

- L1/L2 仅在同图依赖 `accepted` 后提示恢复，并标明验收事件序号；恢复或过期后提示滚出，不自动恢复任务。
- `resume_after` 是既有 `task.skipped` 的可选字段。非法依赖在写入前拒绝；旧账本无需迁移，无归属历史只标记为 `ambiguous_history`。
- C-01 真红，C-02/C-03 逐条转绿；12 项专项测试、202 项定向回归通过。架构检查退出 0，`W_ARCH_PLANNED_MATERIALIZED` 共 7 条。

验收回执：`dispatch/DRW-0023/T06/report.md:1`。未写 Git 或真实账本。