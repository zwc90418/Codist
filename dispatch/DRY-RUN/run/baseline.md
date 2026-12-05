# 派工基线（督导写，worker 只读）

- 派工时刻：dispatch/DRY-RUN/report.md 不存在；dry-run.md 两份是出图侧静态检查（不是干跑），将由本任务覆盖。
- 现状：DRW-0020 / DRW-0021 各 rev1、未注册；PRD rev33 / ARCH rev19 已注册。
- 只允许写：drawings/DRW-0020/dry-run.md 与 drawings/DRW-0021/dry-run.md（即 dispatch/<图>/dry-run.md）、dispatch/DRY-RUN/**。
- 不 Git、不碰 src/tests/docs/ledger/reviews。
