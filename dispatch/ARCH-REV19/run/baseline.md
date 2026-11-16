# 派工基线（督导写，worker 只读）

- 派工时 `dispatch/ARCH-REV19/report.md`、`blocked.md`、`codex-r*.md` 都不存在；`run/gates.log` 0 行。
- `reviews/ARCH-0001.rev19.review.json` 派工时不存在（只有 `reviews/ARCH-0001.rev19.placeholder.json`）。
- 允许写：`dispatch/ARCH-REV19/`、`reviews/ARCH-0001.rev19.review.json`、`src/codist/review_debt.py`、
  `tests/test_review_debt*.py`、`reviews/REVIEW-DEBT.json`（只改 reason 文案 + 第 22 条 status）。
- 禁区：`ledger/ prd/ drawings/ arch/` 的既有内容；不 Git。
