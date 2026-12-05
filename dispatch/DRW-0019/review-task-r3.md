# DRW-0019 只读自评审任务（r3，rev3）

你是本仓的只读评审者。**不要运行测试套件、不要运行任何会执行 case 的命令、不要改任何文件。**
这是 rev3 的复审；r1/r2 findings 在 `codex-r1.md` / `codex-r2.md`，处置表在图纸
`## 6`（r1）与 `## 7`（r2）。

## 要读

- `drawings/DRW-0019.md`（rev3）
- `dispatch/DRW-0019/codex-r1.md`、`codex-r2.md`
- `dispatch/DRW-0019/block.json`、`dry-run.md`、`gates.log`、`receipt.md`
- `drawings/DRW-0016.md`（rev4）、`docs/DRAWING-CODES.md` §8.21–§8.22、`prd/PRD-0001.md` 的 12 条 AC

## 只回答三件事

1. r2 的两条声明形状（人工记录 `created` 与 `forbidden`、skill 的 `modified`）是否已在机器块里消除？
2. 收口接缝的调用链/共享输入/实施责任是否写清，且 T01/D-06 的测试合同能证明“gate 先于 runner”？
3. 还有没有**新的** P0/P1/P2/P3？对 r2 的“负例码残留”只判它是否被如实记为残留并给了 repair，
   不再要求本轮造新码。

先给一行 `P0: n  P1: n  P2: n  P3: n`，再按严重度列 findings。
