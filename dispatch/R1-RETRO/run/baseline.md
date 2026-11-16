# 派工基线（督导写，worker 只读）

- 派工时 `dispatch/R1-RETRO/report.md`、`blocked.md`、`codex-r*.md` 都不存在；`run/gates.log` 0 行。
- 派工时 `review_debt check` exit 2，3 条 `E_REVIEW_DEBT_UNCONSUMED`（items 20/23/24）。
- 允许写：`src/codist/review_debt.py`、`tests/test_review_debt*.py`、`docs/PROGRESS.md`、`dispatch/R1-RETRO/`。
- 禁区：`prd/ arch/ drawings/ ledger/ reviews/`；不 Git。
