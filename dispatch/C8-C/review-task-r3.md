# 评审任务：C8-C r3 复审（只看 P0/P1 是否还挡住）

先读 `dispatch/C8-C/codex-r2.md` 与 `report-r3.md`。只读；可跑单个测试模块；不跑全量。

本轮修了两条：
- P1-1：`prd register` 一次取时刻，`today` 从它派生，同一时刻交给评审门判豁免；`confirmation.at` 只记录签署时间。
- P2-1：`check_file`/`validate_machine`/`run_checks`/`prd.register_file` 统一走 `verdict_day(now, today)`（派生本地日 + 冲突即拒）。

## 请只回答两件事

1. **P0/P1**：这两条是否真的关掉？还有没有能让「同一个时刻」被两处不同判据解释、或能绕过 `verdict_day` 的公共边界（列公共入口清单逐一核对：`drawing.*`、`prd.*`、`closure.*`、`portability.*`、`impact.*`、`drawing_checks.*`）。
2. **有没有本轮新引入的** P0/P1（例如 `verdict_day` 的异常类型/文案与既有调用方不兼容、`--now` 缺省路径取钟次数变化导致的重复取钟、`prd.register_file` 单传 `today` 的旧调用语义变化）。

P2/P3 请合并成一段、最多 5 行，不再逐条展开（督导会把它们记成债，下一轮再处理）。最后一行 `REVIEW: pass` 或 `REVIEW: blocked`（只有 P0/P1 才 blocked）。
