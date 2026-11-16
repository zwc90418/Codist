# 派工基线（督导写，worker 只读）

- 派工时 `dispatch/RUN9-P2B/report.md`、`blocked.md`、`codex-r*.md` 都不存在；`run/gates.log` 0 行。
- 只允许改：`src/codist/review_model.py`、`src/codist/review.py`（仅 artifact.rev 写入口）、
  `tests/test_review_model*.py`、`skills/codist-*/SKILL.md`。
- 禁区：`prd/ arch/ drawings/ ledger/ reviews/`；不 Git。
