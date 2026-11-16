# 派工基线（督导写，worker 只读）

- 派工时 `dispatch/A3-DRW-0016/report.md`、`blocked.md`、`codex-r*.md` 都不存在；`run/gates.log` 0 行。
- 派工时 `reviews/DRW-0016.rev5.review.json` 不存在；`drawings/DRW-0016.md` 是 rev4 / @7。
- 督导会写 `operator.override`（scope={DRW-0016, revision:5}）。
- 允许写：`drawings/DRW-0016.md`、必要的 `tests/` 新增、`dispatch/DRW-0016/dry-run.md`、
  `dispatch/A3-DRW-0016/`、`reviews/DRW-0016.rev5.review.json`。
- 禁区：其它图纸、`prd/ arch/ ledger/`、`reviews/P2-DEBT.json`；真仓库不跑 `--stage full`；不 Git。
