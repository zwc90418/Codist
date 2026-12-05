**STATUS: blocked**。`DRW-0008` 保留 rev4（`codist/drawing@5`），未迁移、签字或注册。

93 个目标测试全部通过，rev4 的 `check --stage list` 也返回 0。但隔离探针确认：缺差距、缺退役日期、仅引用计划、检查器读取系统时钟、允许清单外新增违反、缺组件边界反例等输入仍被放行。现有测试通过不能证明这些验收条款已兑现。

- 逐条对账与阻塞清单：`dispatch/A2-DRW-0008/audit.md:5`、`dispatch/A2-DRW-0008/blocked.md:7`
- 实测输出与报告：`dispatch/A2-DRW-0008/run/04-audit-probe.out:4`、`dispatch/A2-DRW-0008/report.md:1`

`propose(repair)`：请督导授权补齐生产门禁，先验证反例被拒，再继续 rev5 迁移。