# 派工基线（督导写，worker 只读）

- 派工时 `dispatch/DRW-0020-REV2/report.md`、`blocked.md`、`codex-r*.md` 都不存在；`run/gates.log` 0 行。
- 派工时 `reviews/DRW-0020.rev2.review.json`、`reviews/DRW-0021.rev2.review.json` 都不存在。
- 允许写：`drawings/DRW-0020.md`、`drawings/DRW-0021.md`、`dispatch/DRW-0020/`、`dispatch/DRW-0021/`、
  上述两份 rev2 评审记录。
- 禁区：`ledger/ prd/ arch/ 其它图纸 reviews/P2-DEBT.json`；不注册（`--stage list` only）；不 Git。
