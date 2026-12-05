# 派工基线（督导写，worker 只读）

- 派工时：`dispatch/FIX-P2A/report.md` 不存在、`blocked.md` 不存在、`codex-r*.md` 不存在。
- `run/gates.log` 在派工时不存在（0 行）。
- `tests/test_worker_contract.py` 不存在（已确认）。
- 本任务只允许改：`src/codist/review_schema.py`、`src/codist/review*.py`（需要时）、
  `src/codist/prd_revision.py`、`tests/test_worker_contract.py`、`tests/test_prd_revision*.py`、
  `docs/`、`skills/` 的相关文案。
- 禁区：`prd/ arch/ drawings/ ledger/ reviews/`；不 Git。
