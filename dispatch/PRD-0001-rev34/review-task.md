# PRD rev34 评审（REQ-77 第二判据改写）

你是独立评审者（只读）。**不许改文件、不许注册 PRD、不许跑全量套件**。可以读代码、图纸与 PRD，
可以跑只读命令（`python -m codist.prd check ...`、`prd_contract_baseline` 相关只读函数、`unittest` 单模块）。

## 对象

- 改动后：`prd/PRD-0001.md`（工作树，`revision` 33 → 34）。
- 改动前：`git show HEAD:prd/PRD-0001.md`。
- 完整 diff 与复算结果：`dispatch/PRD-0001-rev34/report.md`。
- 背景决定：操作员 2026-11-18 认可「结构重复的第二判据用『验收命令集合相同』会误判」——
  不同 REQ 合法共用同一条命令（例如都跑 `python -m codist.arch check`）。

## 必须逐条回答（每条写出核了什么、怎么核的、引用 文件:行）

1. **改动面**：工作树与 `HEAD` 的差异是否**只有**四处——REQ-77 的第二分句、`revision`、
   `confirmation`（含 digest/authorization/at）、正文版本记录一段？逐字确认其余 151 条 REQ 与
   全部 178 条 AC 未变（可用 `git show` + 解析比对，写出比较方法）。
2. **新判据是否真的消除误判**：新文本要求「两条 REQ 的 `source_refs` 锚点集合相同，且都只指向同一个
   非空 AC 集合（该集合只被这两条 REQ 引用）」。举一个旧判据会误判、新判据不会的例子，并说明它是否
   被新文本覆盖；再举一个「同锚点 + 同 AC 集合但确实是两条不同 REQ」的反例，说明新判据会不会误拒，
   以及这种误拒是否由「AC 集合只被这两条 REQ 引用」这条限定排除。
3. **新判据可实现性**：以 `src/codist/prd_duplicates.py` 的现有实现为准，判断这条文本现在能不能被机器判；
   如果不能，明确写出「属于 C5 未实现项」，并确认图纸/文档没有把它写成已实现。
4. **签名身份**：`confirmation.by` 是否为 `operator`，`authorization` 是否带操作员授权来源与决定原文；
   `digest`/`prd_hash` 是否能按 `codist.prd_schema.confirmation_hash` 与 `codist.canonical.prd_hash`
   重算出与落盘一致的值（自己算一遍，写出两个十六进制值）。
5. **AC-96 是否仍然自洽**：`AC-96` 的 `criterion` 说「不同锚点、不同验收的相似 REQ 不被误拒」，
   在新判据下是否仍然成立（不再要求改写，但要说清它验证的是哪一侧）。
6. **没有顺手放宽别的东西**：`scope`、`acceptance` 引用、`origin`、`source_refs` 有没有被改；
   有没有把 `E_PRD_CONTRACT_DEBT` 之类基线冻结项顺手清掉。

## 结论格式

首行：`**P0：n；P1：n；P2：n。{可以/不可以}注册为 PRD-0001 rev34。**`
然后逐项复核表（项 / 结论 / 实测证据 / 残留），最后"最小修复面"（无 P1 就写"无"）。
P1 必须附可复现证据（命令 + 退出码，或 行号 + 原文对比）。
