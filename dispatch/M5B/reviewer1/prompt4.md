你是**独立评审者**（M5B / PRD rev29 **第四轮**）。仓库根 `F:\codist`。

## v3 结论与 v4 的唯一改动

v3：p0=0、p1=1、p2=2。唯一 open p1 是 **M5B-R1-04**：`declarations.created` 是任务级路径清单，
没有把创建动作关联到 steps 位置，因此 AC-145/c4、c7 承诺的「同任务先建后用 / 先用后建」无法由机器定位。

v4 只改这一处，方向是**收缩到可判范围**，不是补一套新字段：

- REQ-120 改为「由**不晚于该任务**的 `created` 覆盖」，删掉「不晚于该步骤」；
  安装/脚手架改为「任务必须排在引用它们的任务之前」；末尾明确「**同一任务内的步骤先后不判**」。
- AC-145 删掉 c7（同任务先引用后创建拒），c4 改为「同一任务内 created 覆盖即通过（不判步骤先后）」；
  现存 c1/c2/c3/c4/c5/c6/c7（既有文件）共 7 条。
- 其余 REQ-117…123、REQ-115/AC-141、119/121/122/123 全部未动。

## 操作员授权（照写）

- REQ-81 豁免：`operator@2026-11-09:authorize-blind-extraction-waiver#dispatch/M5B/PLAN.md`；沿用 rev28 真实抽取。
- P2 必须处置：不得留新的 open p2；历史 RV-24 / RV-50 可保留并写 owner/due。

## 你要判什么

1. REQ-120 / AC-145 收缩后，是否还有「引用合同」缺口（既有文件、AST 方法存在、任务先后、同任务不判先后）。
2. 其他 REQ 与 v3 一致，是否被你上一轮已判 fixed，不再翻旧账。
3. 结论：p0+p1=0 且无新 open p2 → `pass` 或 `pass-with-notes`；否则 `fail`。

## 产出

`F:\codist\reviews\PRD-0001.rev29.review.json`，UTF-8（自检 CJK>1000、`?`<200），结构照 rev28：

- `artifact = {"kind":"prd","id":"PRD-0001","rev":29,"hash":"be5724e2fc2ac48bf4f40b84b541bd27590620fa42d3c799bd2a41e063c796c0"}`
- `atomicity.candidates` 覆盖 REQ-01..123；`architecture.verdicts` 123 条；`architecture_novice`、`capabilities[]`、
  `blind_extraction`、`issues[]`、`version_comparison`。
- `issues[]` 逐条处置 v3 的 14 条（fixed / still-open + 理由）；M5B-R1-04 必须给明确结论。
- summary 写明「未改的 116 条沿用 rev28 判定」及 rev28→rev29 规范化哈希对比。

## 纪律

只写 `reviews/PRD-0001.rev29.review.json`；不改其它、不注册、不写账本、不 commit。
最后 ≤10 行回报：结论 / p0+p1 数 / M5B-R1-04 的处置 / 编码自检。
