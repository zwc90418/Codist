# DRW-0019 只读自评审任务（r1）

你是本仓的只读评审者。**不要运行测试套件、不要运行任何会执行 case 的命令、不要改任何文件。**
只读下列制品并给出 P0/P1/P2/P3 findings。

## 要读的文件

- `drawings/DRW-0019.md`（正文 + `codist/drawing@7` 机器块；已注册 rev1）
- `dispatch/DRW-0019/block.json`（生成源，机器块未签名的同一份）
- `dispatch/DRW-0019/dry-run.md`
- `dispatch/DRW-0019/gates.log`
- `dispatch/DRW-0019/receipt.md`（若已存在）
- 对照模板：`drawings/DRW-0016.md`（rev4）
- 判据：`skills/codist-flow/SKILL.md` 的 `@7` 教学、`docs/DRAWING-CODES.md` §8.21–§8.22
- 12 条 AC 原文：`prd/PRD-0001.md` 里的 AC-22/26/27/28/40/41/42/43/46/47/48/73 与 REQ-15/18/19/29/30/31/33/57
- 里程碑事实：`docs/plan.milestones.json` 的 M6

## 四个问题（逐条回答，引用行号或字段路径）

1. 12 条 AC 是否每条都有真实步骤认领？`cases` 型的 AC-27/AC-28 是否 8 个 case 全被
   本任务某步 `expect` 点名、case 命令是否逐字来自 PRD？有没有把未实现的测试写成已通过
   （green 步骤现在应当会失败，但图里是否声称它们已经绿了）？
2. red 步骤是否真的指向测试（`-m unittest` + `AssertionError`/`test_*`），且 red 点名的
   调用边与本步命令一致？wiring 负例是否绑了 `DRAWING_CODES` 闭集里的真实码，还是为了
   过门禁编了一个码？
3. 有没有为过门禁删 AC/case/步骤、把 manual 改 machine、把拒绝改成 warning，或把判据写弱？
4. 任务切分（T01/T02/T03）与 `architecture.modules`（review_debt / review_channel /
   doctor / plan）是否与 12 条 AC 的实现面一致？特别检查：
   - `codist.findings` / `codist.rules` 是薄 CLI、判定归 `review_debt` / `doctor` 的写法是否成立；
   - `review_channel` 与 DRW-0016 T12 同文件、两图不同符号的边界是否写清；
   - AC-40/43/46/47 的 manual 半是否只声明未验证，没有写成已通过。

## 输出格式

先给一行 `P0: n  P1: n  P2: n  P3: n`，然后按严重度列 findings：
`[P?] 路径:行 — 问题 — 建议修法`。没有问题的维度写“无”。不要改文件，不要跑测试。
