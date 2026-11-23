已提交 `propose(repair)` 并停工。请督导把 `src/codist/plan_model.py:74` 补登到 T06 写集。

第六轮评审未通过（3 条 P1）。已用临时账本复现：旧暂缓没有图纸归属，`fold_skips` 会把它归到调用方图纸，导致恢复原任务时，无关图纸也可能报 `E_DEPEND_SKIPPED`。仅让新恢复继续不带归属也不安全：可能误清另一张图的独立暂缓。复现和修复申请见 `dispatch/DRW-0023/T06/propose-r6.md:1`。

C-01 已真实红测；AC-191 c1/c2、9 条专项测试和 199 条相关回归均通过。架构检查退出 0，`W_ARCH_PLANNED_MATERIALIZED` 共 7 条，未新增其他告警。按约定，未写回执内容、未写 Git。