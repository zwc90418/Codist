# DRW-0023 rev4 / T05：第七轮独立复审

沿用 `review-task-r5.md` 的只读约束、JSON 输出格式和审阅范围；以 `ruling.md`、`ruling-2.md` 为准。不运行测试、不写工作区或 Git。

复核 `review-r6.json` 的 P2：尝试顺序只确定已被成功、解阻、完成或收口淘汰的旧尝试；未被淘汰的收尾按 `dispatch.ended.seq` 选最新结果及阻塞码。新增回归覆盖两次失败逆序落账，保留新尝试已成功时迟到旧失败不复活的回归；任务键与自审逻辑不变。

`r7-evidence.out` 为最终复跑，`C-01.out` 保留创建前真红。查 C-02 至 C-04、CLI `--help` 与真实 tiers、空 L2、架构告警差集及独立字节复算。按实际缺陷给 pass/fail，不以本说明代替独立判断。
