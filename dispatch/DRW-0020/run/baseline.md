# 派工基线（督导写，worker 只读）

- 派工时刻：`drawings/DRW-0020.md` 不存在；`dispatch/DRW-0020/report.md`、`blocked.md`、`codex-r*.md` 均不存在。
- 现状：PRD-0001 rev32 已注册；ARCH-0001 rev18 已注册（账本 seq243，`arch_hash=fed7b623…`）；`docs/MILESTONES.draft.md` 正在另一路升 rev23（M7 = worker 运行时），本图声明 `milestone M7` 依赖它。
- 只允许写：`drawings/DRW-0020.md`、`dispatch/DRW-0020/**`。
- 不 Git、不动 `prd/`、`arch/`、`ledger/`、`reviews/`、`src/`、`tests/`、`docs/`。
