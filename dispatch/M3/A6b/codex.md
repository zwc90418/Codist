P0=1 / P1=0 / P2=0

[P0] [report.md](<仓库根>/dispatch/M3/A6b/report.md:17)–[report.md](<仓库根>/dispatch/M3/A6b/report.md:156)：报告称所有写盘仅限 A6b 与 dry-run，并把 §5 标为当前状态；当前 `git status` 另有 `docs/PROGRESS.md` 与 5 个 `tests/*.py` 改动（均晚于报告 mtime），未被归因。→ 工作区静止后刷新 §0/§5 及归因表，明确这些文件的 owner 与是否属于本轮证据，再重新取状态快照；无需回滚督导注册。

其余核对通过：三候选与注册块去掉 `confirmation` 后逐字段一致，三组 hash、registry、seq154/157/158 与 JSON 产物一致；ARCH pin、模块/层、`_ledger_recover` 修法、引用链、T03 14 条 expected 和范围 diff 均未发现内容缺陷。

存在 1 条未处置 P0；未发现未处置 P1。