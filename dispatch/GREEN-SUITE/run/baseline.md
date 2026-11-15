# 派工基线（督导写，worker 只读）

- 派工时刻：report.md / blocked.md / codex-r*.md 均不存在。
- 全量套件当时：17 条失败（清单见 prompt.md）。
- 只允许改：tests/**、docs/PROGRESS.md（工具生成）、docs/DRAWING-CODES.md（只补 E_DRY_RUN_OPEN 的 fix 行）、src/codist/**（仅当重生成需要）、dispatch/GREEN-SUITE/**。
- 不 Git、不动 ledger/prd/arch/drawings/reviews。
