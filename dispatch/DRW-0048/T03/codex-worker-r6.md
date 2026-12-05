run6 的 P1 已修复。`src/codist/ledger_core.py:967` 验链时使用真实封套 `object.kind`，写入语义不变。

回归测试 `tests/test_m10_redispatch.py:246` 确认：即使哈希链完整，`system` 封套的 `@2/BLOCK_NO_ROUTE` 也会被 `verified_events()` 以 `E_SEGMENT_TAMPERED` 拒绝；相同记录使用 `task` 封套仍正常交付。

七套指定测试和图纸检查均通过；1 个 symlink 子例因环境跳过。只读状态检查列出九条声明路径。已更新 `dispatch/DRW-0048/T03/draft.md:3`，保留 `STATUS: draft`；未写 Git，未生成 `report.md`。