# 派工基线（督导写，worker 只读）

- 派工时刻：`dispatch/ARCH-REV18/report.md`、`blocked.md`、`codex-r*.md` 均不存在；`reviews/ARCH-0001.rev18.review.json` 不存在。
- 现状：`arch/ARCH-0001.md` = rev17，钉 PRD rev31；`arch check` 报 `E_ARCH_PRD_NOT_LATEST`（exit 2）。PRD-0001 已注册 rev32（`prd_hash=ce1a577a…`，账本 seq242）。
- 只允许写：`arch/ARCH-0001.md`、`dispatch/ARCH-REV18/**`、`reviews/ARCH-0001.rev18.review.json`。
- 并发：`src/codist/` 可能正被另一路 worker 改（注册门统一），全量套件的失败按归属归因，不追不修。
