# 派工基线（督导写，worker 只读）

- 派工时 `dispatch/A1-DRW-0018/report.md`、`blocked.md`、`codex-r*.md` 都不存在；`run/gates.log` 0 行。
- 派工时 `reviews/DRW-0018.rev4.review.json` 不存在；`dispatch/DRW-0018/dry-run.md` 不存在（rev3 时没有干跑记录）。
- 督导已在真账本写入 `drawing.reopened`（DRW-0018 rev3）与 `operator.override`（scope revision 4）。
- 允许写：`drawings/DRW-0018.md`、`dispatch/DRW-0018/dry-run.md`、`dispatch/A1-DRW-0018/`、
  `reviews/DRW-0018.rev4.review.json`。
- 禁区：其它图纸、`prd/ arch/ ledger/`、`reviews/P2-DEBT.json`；真仓库不跑 `--stage full`；不 Git。
