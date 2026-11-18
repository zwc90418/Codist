# DRW-0008 rev5 评审（`codist/drawing@7`，第三轮迁移）

你是独立评审者（只读）。**不许改文件、不许跑全量测试套件、不许注册**；可以读代码与图纸、可以在临时目录跑
`codist.drawing check` / `codist.arch check` 的真实入口。

## 对象

- 图纸：`drawings/DRW-0008.md`（`codist/drawing@7` rev5，钉 PRD-0001 rev33 / ARCH-0001 rev20）。
- 本轮证据：`dispatch/A2-DRW-0008/run/03-audit-matrix.out`（第三轮段）、`run/08-r3-targets.out`、
  `run/09-r3-contract.out`、`run/10-r3-check-list.out`、`report-r3.md`、`receipt.md`。
- 对照基线：`drawings/archive/DRW-0008.rev4.md`（若有）/ `git show HEAD:drawings/DRW-0008.md` 是 rev4。

## 必须逐条回答（每条写出你核了什么、怎么核的、引用 文件:行）

1. **十条分句对账是否属实**：`run/03-audit-matrix.out` 的「第三轮」段说 9 closed / 1 open。逐条抽验：
   至少亲手跑 3 条它声称 closed 的门（用临时根或真仓只读命令），确认退出码与它写的一致；
   确认 `AC-104.3` 那条确实是 open（跑 `python -m codist.arch check arch/ARCH-0001.md --json` 并检查
   `arch_evidence.check` 的调用签名，或用 `unittest` 的 patch 探针）。
2. **`G-3` 挂账是否诚实**：rev5 的 `must_not` 与 `done_when.fail` 是否都点名 AC-104.3 与 G-3，
   且没有别处把 AC-104.3 写成已验 / 把时钟扫描或 ctx builder 单测当作注入证据。
3. **pin 与 scope**：`prd` 与 `architecture.arch` 的 revision/hash 是否等于账本里最新注册的
   PRD rev33（`133accf1…`）与 ARCH rev20（`77086050…`）；scope 是否仍为 REQ-82..85 / AC-101..104，
   有没有悄悄丢 AC/REQ。
4. **wiring 与实测一致**：任选 3 条 wiring，读对应源码确认 `from`/`to` 的符号真实存在且调用方向成立；
   确认没有把已移交的 `drawing` 模块再声明成本图模块。
5. **`done_when` 可复跑**：抽 3 个 task，按 `receipts` 指到的 `run/09-r3-contract.out` 行号核对
   命令与期望退出码；确认没有把"模块级 unittest 全跑"这类会挂死/不可复跑的写法塞进步骤。
6. **退步检查**：rev4 → rev5 有没有删除既有交付物/AC 覆盖/traces、有没有把 `must_not` 的条目删掉。
7. **已知的三条机械阻塞**（`--stage list` 当前只剩评审占位那条）：督导向你确认
   影响面记录 `arch/impacts/PRD-0001.rev33__ARCH-0001.rev20.json`（level=minor）与
   `dispatch/DRW-0008/dry-run.md` 的 rev5 段是**同一批事实**，不是绕过；如你认为 level=minor 不成立，
   按 P1 记并给理由。

## 结论格式

首行：`**P0：n；P1：n；P2：n。{可以/不可以}注册为 DRW-0008 rev5。**`
然后逐项复核表（项 / 结论 / 实测证据 / 残留），最后"最小修复面"（无 P1 就写"无"）。
P1 必须附可复现证据（命令 + 退出码，或图纸字段 + 源码行号）。
