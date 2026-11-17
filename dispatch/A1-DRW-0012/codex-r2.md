结论: pass-with-notes  
P0: 0  
P1: 0  
P2: 0  
P3/notes:

1. F-01～F-06 均已实修：W-11～W-15 为 exit 2 且有 `error_code`；`--of` 的 0/2/9 拒绝由 `test_wrong_of_is_refused` 覆盖；T05/C-03 已指向 `SkipLedgerShapeTest`；F-04 已明确 C-04/C-05 为单次入口、复位前置、可重复证据在 C-01；F-05 已写明 ADR-009 顺序及两阶段失败语义；W-16～W-20 已改回自身编号。[DRW-0012.md:502](F:/codist/drawings/DRW-0012.md:502) [DRW-0012.md:1258](F:/codist/drawings/DRW-0012.md:1258) [DRW-0012.md:1676](F:/codist/drawings/DRW-0012.md:1676)

2. `@7` 迁移范围一致：6 个任务、19 个步骤、5 个入口、29 个交付物、23 条 wiring；rev1 没有任务、入口、既有 wiring 或交付物被删除，只新增了 W-22/W-23 及对应覆盖。EP-03/EP-04 均指向已注册的 DRW-0004 rev6，命令与其入口签名一致。[DRW-0012.md:67](F:/codist/drawings/DRW-0012.md:67) [DRW-0012.md:292](F:/codist/drawings/DRW-0012.md:292)

3. 证据可复核：`summary.json` 有 19 步、23 条负例，逐项 exit 与图纸期望一致；W-20～W-23 的直证在 `.code.txt`；C-04/C-05 的第二轮耗尽预算现象也被 `second-acceptance.out` 记录。文件 SHA-256 与给定值一致，`a33906cb` 前缀在干跑记录中出现。[summary.json:1](F:/codist/dispatch/A1-DRW-0012/run/dryrun/summary.json:1) [dry-run.md:40](F:/codist/dispatch/DRW-0012/dry-run.md:40) [second-acceptance.out:1](F:/codist/dispatch/A1-DRW-0012/run/dryrun/second-acceptance.out:1)

4. 当前图纸与 rev2 干跑文本中已没有 `E2E-E1/E2E-E2` 或“可重复验收路径是 C-04/C-05”的残留。W-07/W-13 等“未知图/任务”表述是有意的负例语义；`review-task-r2.md` 中仍出现旧措辞，但它是在记录本轮审查问题，不是 rev2 契约。[review-task-r2.md:7](F:/codist/dispatch/A1-DRW-0012/review-task-r2.md:7)

5. q4 不能完全判定为“只改了列出的文件”：当前工作树还显示 `ledger/current.jsonl` 被修改，且有 A1-DRW-0013/0014/0015、DRW-0019/T03 的 43 个未跟踪文件；`ledger` 新增行是带 capability 的 DRW-0012 `operator.override`，可能是授权事件，但现有证据无法证明这些并发改动均不属于本轮。[git-status.out:1](F:/codist/dispatch/A1-DRW-0012/run/git-status.out:1) [current.jsonl:269](F:/codist/ledger/current.jsonl:269)

建议：验收前由 supervisor 对上述并发工作树改动明确分区或授权，并重新采集 status。