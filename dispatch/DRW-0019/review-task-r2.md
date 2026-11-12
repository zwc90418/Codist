# DRW-0019 只读自评审任务（r2，rev2）

你是本仓的只读评审者。**不要运行测试套件、不要运行任何会执行 case 的命令、不要改任何文件。**
这是对 rev2 的复审；r1 的 findings 在 `dispatch/DRW-0019/codex-r1.md`，处置表在图纸
`## 6. 自评审 r1 的处置（rev2 改动）`。

## 要读的文件

- `drawings/DRW-0019.md`（rev2 正文 + 机器块）
- `dispatch/DRW-0019/codex-r1.md`（r1 findings）
- `dispatch/DRW-0019/block.json`、`dispatch/DRW-0019/dry-run.md`、`dispatch/DRW-0019/gates.log`
- `dispatch/DRW-0019/receipt.md`
- 对照：`drawings/DRW-0016.md`（rev4）、`skills/codist-flow/SKILL.md`、`docs/DRAWING-CODES.md` §8.21–§8.22
- 12 条 AC 原文：`prd/PRD-0001.md` 的 AC-22/26/27/28/40/41/42/43/46/47/48/73

## 复审问题

1. r1 的 5 条 P2 与 2 条 P3 是否逐条关闭？特别核对：
   - 负例码是否与场景的领域合同对得上（§4 的码语义表），还是仍只是闭集成员；
   - AC-42 是否同时有“BOM 拒绝”和“合法编码但内容过期拒绝”两条反例（EP-16/W-16/C-14/C-15）；
   - `dispatch/M6/manual.jsonl` 是否进了 `created`，与 `forbidden` 的“证据 vs 实现写权”解释是否成立；
   - 五片 skill + router 是否有真实交付物（D-12）与 created/modified 落点，夹具不再替代真实文件；
   - `review_debt#closure_gate` 与 DRW-0016 `closure#run_cases` / `review_checks#gates` 的接缝是否唯一且可验证。
2. rev2 是否只改 r1 的缺口、没有删 AC/case/步骤、没有把 manual 改 machine、没有把判据写弱？
3. 16 条 wiring、27 个步骤、12 条 AC、8 个 case 的计数是否与机器块一致？每条 AC 是否仍有真实步骤认领？
4. 还有没有新的 P0/P1/P2/P3？

## 输出格式

先给一行 `P0: n  P1: n  P2: n  P3: n`，然后按严重度列 findings：
`[P?] 路径:行 — 问题 — 建议修法`。没有问题的维度写“无”。不要改文件，不要跑测试。
