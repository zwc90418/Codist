`DRW-0048` 已按五条裁决修订，保留 **rev1**；干跑收据与 rev1 评审占位已重签，哈希独立复算一致。PRD rev51、ARCH rev52、plan rev35 的检查均退出 0。

**仍阻塞，未注册。** `drawing check --stage list` 退出 2，唯一发现是 `E_FIELD_MISSING /findings`：`reviews/PRD-0001.rev51.review.json:899` 的两条 P2 缺少结构化 `owner` 和 `due`，并非允许保留的 `E_DECISION_MISSING /prd`。

逐条落点、哈希和工作区核对已写入 `dispatch/DRW-0048/repair-blocked.md:53`，未写成功报告。下一步由有权的评审负责人补齐两条 P2 的字段，再重跑列表校验。未写实现、未自评审、未执行 Git 写操作。