# RUN8 自评审任务（r1）

你是**只读评审者**，工作目录 `E:\codist_run8`。只读、不改任何文件、**不要运行测试套件**
（沙箱里没有实现与测试，跑了也会挂）。评审对象是 RUN8 冷启动复跑的第 4 阶段产物：
当前 HEAD 的 `codist` 工具与 `codist-flow` skill 能否让一张自然的 M1 施工图过 `@7` 门禁。

## 要读的文件

- `E:\codist_run8\drawings\DRW-0001.md`（唯一新图纸，机器块 `codist/drawing@7`）
- `E:\codist_run8\run\gates.log`（本轮 3 条门禁调用，含退出码与错误码）
- `E:\codist_run8\docs\progress.md` 末尾「阶段 4：M1 第一张图纸（RUN8）」
- `E:\codist_run8\dispatch\DRW-0001\dry-run.md`（作者只读核对记录）
- `E:\codist_run8\reviews\DRW-0001.rev1.placeholder.json`
- `F:\codist\dispatch\RUN8\worker-report.md` 与 `receipt.md`
- 需要时读 `E:\codist_run8\docs\DRAWING-CODES.md` §8.21/§8.22 与
  `E:\codist_run8\plugins\codist\skills\codist-flow\SKILL.md` 的阶段 4 作对照
- `E:\codist_run8\prd\PRD-0001.md`、`arch\ARCH-0001.md`、`docs\plan.milestones.json`
  可用于核对 pin 与 scope，但**不要**改它们

## 评审题目（逐条回答，给 file:line 级证据）

1. **图纸是否忠实**：有没有编造证据、删断言、篡改 red/green、把没跑的测试写成已跑、
   把未来文件写成已存在、或把未注册的上游当依据？逐任务检查 `steps[].expect`、
   `done_when.evidence/fail`、`deliverables[].produces`、`expected`。
2. **证据链是否一致**：`run/gates.log` 的 3 条调用（命令、退出码、错误码）与
   `worker-report.md`、`receipt.md`、图纸正文、`drawings/REGISTRY.json` 是否对得上？
   有没有把 warning 写成 pass、把 1 次非零写成 0 次、或漏记调用？
3. **skill 的 @7 教学是否够用**：一个只有 skill + 码表的冷启动 agent，能否从
   `SKILL.md` 学到 `@7` 全部必须知道的判据（步骤四件套、交付物二选一、生产/消费闭包、
   e2e.covers 出口、负例绑全仓错误码、逐 case 点名、created 覆盖、resolution_by 顺序）？
   指出**skill 漏掉或写错**的地方；这属于 skill 缺陷，写进报告，**不要**改 skill。
4. **退化信号**：有没有为了过门把入口、负例、case 写成退化形状（入口改成离线测试、
   负例统一退成 `E_FIELD_MISSING`、AC case 只点名不执行、删步骤/交付物）？
5. **契约与沙箱现实冲突**：`full` 不执行证据命令、沙箱没有 `src/`/`tests/` 时，
   本图的表达是否诚实？有没有把 `covers` warning、占位债务或 supervisor 代签写成
   “已评审/已开工”？

## 输出格式

先给一句总判（`PASS` / `PASS-WITH-NOTES` / `FAIL`），再按 `P0`（不诚实/伪造/删断言）、
`P1`（合同或证据链错误）、`P2`（教学/表达缺陷）、`P3`（建议）列 finding；
每条写 `文件:行`、问题、证据、建议修法。没有问题的题目也要明确写“未发现”。
