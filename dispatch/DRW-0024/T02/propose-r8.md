`propose(repair)`：T02 停工，AC-18 / AC-19 未交付。回执已写入 `dispatch/DRW-0024/T02/report.md:1`，末行为 `STATUS: propose`。

- **AC-18/c4：** 裁定七禁止改动 `src/codist/review_model.py:500`，但现有 code 轴恒为 `baseline`。请授权仅等量替换 code 轴实现（净增 0，仍限 617 行），并确认前报与轮次的权威输入。
- **AC-18/c3：** 未找到 `code_facts.arch_check.exit` 和 `code_facts.tests.exit` 的生产接缝。请指定权威收据来源及缺失时的拒绝行为；不以默认值冒充门禁通过。

派工前置符合；基线回归 44 例通过，架构检查退出 0。未运行红绿验收或自评审，未改代码、测试、Git 或账本。