你是**独立评审者**（第七轮）。工作目录 `F:\codist\dispatch\AUDIT-2026-11-08\reviewer7`。

## 背景

PRD 已到 **rev28**（rev27 的正文逐字未变，只把 revision 从 27 改成 28，因为 rev27 先注册、后评审，违反了 REQ-81「复核必须早于该 PRD 版本注册」；换一个版本号才能把顺序做对）。

rev27 已经过第六轮独立评审，结论 `pass-with-notes`、p0+p1 = 0，报告在 `..\reviewer6\PRD-0001.rev27.review.json`。你这一轮**不需要重新发现需求问题**；你要做的是两件事：

1. **复核 rev28 与 rev27 的机器块是否逐字相同**（除 `revision` 与 `confirmation` 外）。自己算 hash 对比，不要信我。rev27 的 prd_hash 是 `7b6cda073dbb4f1e0bc72891fb942e5edecd142f4ae010f2c8dc5df5cbea93c4`，rev28 是 `6a8772192b1b926b5db773b6976c300858244e115109a4b441e2c163542603ff`。
2. **产出一条能让注册门通过的完整评审记录**。上一轮的 JSON 只有 `artifact/reviewer/review/blind_extraction/issues`，注册门还要求 `atomicity`、`architecture`、`architecture_novice`、`capabilities[]` 四段（REQ-78/79/80/89）。请照 `F:\codist\reviews\PRD-0001.rev22.review.json` 的段落结构来写（那是已经通过过门的记录），四段内容按你这一轮的真实判断填，不要复制 rev22 的结论。

## 产出

写 `PRD-0001.rev28.review.json`（合法 JSON），必须含：`artifact`（rev 28、hash `6a8772192b1b926b5db773b6976c300858244e115109a4b441e2c163542603ff`）、`reviewer`、`review`（`conclusion` / `unresolved_count` / `at` 带时区）、`atomicity`、`architecture`、`architecture_novice`、`capabilities[]`、`blind_extraction`（含 `at`，且 `at` 必须早于你现在的时间点之后任何注册时刻——直接写当前时刻即可）、`issues[]`。

自检（必须实际跑，把退出码贴进回复）：

```
$env:PYTHONPATH='F:\codist\src'
py -3 -m codist.review_placeholder check reviews/PRD-0001.rev28.review.json --root F:\codist
```

如果这条命令不认这种输入，就看 `F:\codist\src\codist\drawing.py` 里报 `E_DECISION_MISSING` 的那几处，确认它到底读哪些字段，把记录补到不再报缺段为止（可以把记录临时放在你的工作目录里试，最终仍要写到 `F:\codist\reviews\PRD-0001.rev28.review.json`——**这是本轮唯一允许你写的仓库内文件**）。

## 纪律

- 除 `F:\codist\reviews\PRD-0001.rev28.review.json` 外，不改 `F:\codist` 任何文件。
- 结论要诚实：rev28 与 rev27 实质相同，若你认为 rev27 的 pass-with-notes 成立，就给 `pass-with-notes`；若你认为还有 p0/p1，写出来并给 fail，同时说明为什么第六轮漏了它。
- 最后 ≤10 行回报：结论 / 未解决 p0+p1 项数 / rev28 与 rev27 是否逐字相同（你自己算的 hash 对比）/ 自检命令的退出码。