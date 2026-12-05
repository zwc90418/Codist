已补完 r3b 的注册夹具迁移。82 个注册许可错误、3 个督导代签失败和 3 条新增 alignment 回归均已消除。[r3b 报告](/F:/codist/dispatch/M10/toolfix-b9/report-r3b.md)

- **C‑1 未达到零错误门槛。** 完整督导套件剩 26 个失败、2 个错误，逐条与独立 HEAD 复跑一致。两个错误都是 wake 用例找不到完成回执。
- **C‑2 至 C‑5 符合预期。** Alignment 只剩 HEAD 的 3 条红。ARCH 棘轮 19/19，waiver 仍是 B18 的既有失败。C‑4 通过 39/39，文档注册和评审分别通过 65/65、206/206。
- **断言和源码改动均为零。** 原注册许可反例保留。`git diff --check` 退出 0，禁写集状态为空。Drawing 和 milestones 的生产迁移留给 r4。