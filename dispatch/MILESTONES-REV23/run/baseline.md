# 派工基线（督导写，worker 只读）

- 派工时刻：`report.md` / `blocked.md` / `codex-r*.md` 均不存在；`reviews/MILESTONES.rev23.review.json` 不存在。
- 现状：PRD-0001 已注册 rev32；ARCH-0001 已注册 rev18（`arch/REGISTRY.json` 最新一条；`arch.registered` 事件在账本里）。
- 现行 `docs/MILESTONES.draft.md` 仍钉 PRD rev31 / ARCH rev17、10 个里程碑。
- 只允许写：`docs/MILESTONES.draft.md`、`dispatch/MILESTONES-REV23/**`、`reviews/MILESTONES.rev23.review.json`。
- 不 Git、不动 `prd/`、`arch/`、`drawings/`、`ledger/`、`src/`、`tests/`、`docs/plan.milestones.json`。
