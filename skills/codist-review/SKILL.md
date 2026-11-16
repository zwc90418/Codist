---
name: codist-review
description: codist 施工链的「评审」片：只读评审的 P0–P3 口径、评审债务清单与核销、收口前的债务清零。只在拿到了评审结论或要处理债务时加载。
---

# 评审（只读，不跑测试套件）

> **一次只加载一片 skill。** 本片只讲“怎么读结论、怎么记债、怎么核销”；
> 出图与派工不在本片。

## 什么时候是这一片

- 手上有 `codex-r*.md` / 评审报告，要把它落成结论与债务；
- 收口前要确认 p1/p2 债清零、p3 债都转了 owner 与到期。

评审者**只读**：不跑测试套件、不写账本、不改产物。评审的结论归下一个 tick，
不进同步判据。

## M6 评审：能做什么 / 不能做什么

- `{python} -m codist.review check --type drawing` **只核已有评审记录**（占位/记录文件的
  形状，以及 `review run` 落盘的 `@2` 机器面逐字段），不生成报告、不判语义结论。RUN9 里它只回
  `records=ok`，冷启动 agent 把它当成
  “评审过了”——**别把 `check` 的 `records=ok` 当成放行**：它只说明记录没坏，不代表有人
  判过内容。
- 要**生成** `codist/review@2` 报告得走 `review run`；它需要 reviewer 通道，离线沙箱
  没有通道，必然走不通。在线 `run` 成功写出的也只是运行记录（空 coverage、未声明
  独立性），不能放行：语义结论始终由**评审者本人**完成。离线时报告更只能由评审者写
  （`reviews/` 下的评审产物），工具只负责校验与门禁；写不出结论就说“评审没发生”，
  不是“过了”。
- 报告必须带 `input`（制品字节哈希 + 上游 pin + rubric 版本）、`coverage`（锚点/REQ/AC/task
  四个面）、`findings[]`、`conclusion`、`brief`；图纸评审还要在 `rubric` 段写 `ac_verdicts`，
  覆盖 scope 里的**全部 AC**。判 `weak` / `unverifiable` 的必须给替代验证（可执行命令或
  可复核文件；人工判定写清 why/judge/due）。其余必填字段与精确形状以
  `src/codist/review_schema.py` 的 `REPORT_FIELDS` 与校验器输出为准——本片不复制字段表。

## P0–P3 是四档，不是形容词

- **P0 / P1 阻塞**：先修再继续派工；P1 没清完不许收口。
- **P2 记收口债**：可以继续施工，但收口时必须清零；**不许**自动降级成 p3。
- **P3 不阻塞**：但必须转成有 owner 与到期的欠账记录，只在报告里写一句不算。

同一处有多条时取**高的那一档**（P0/P1 取 P0，P1/P2 取 P1，P2/P3 取 P2）。
口径的权威是 `src/codist/prompts/review.md` 与 `codist.review_debt` 的策略常量；
码表在 `docs/DRAWING-CODES.md`，债务字段以校验器报错与 `fix` 行为准——本片不复制它们。

## 查债与核销

```bat
{python} -m codist.findings --severity p2 --open
{python} -m codist.review_debt list
{python} -m codist.review_debt check
```

- `findings --severity p2 --open` 只列未关闭的 p2；`--severity` 是闭集，写错档位直接拒。
- `review_debt check` 判清单的形状与到期；退出 0 才算债干净。
- 核销是**写一条新的债务记录**（状态改成已关闭），不是把旧行删掉；删行等于伪造清零。

## 收口前的债门

```bat
{python} -m codist.closure check --milestone M6
```

p1/p2 未关闭时收口必须被拒；p3 必须已经有 owner 与到期条件。
本片只读结论，不代 `closure` 判断。

## 不该做

- 不把 p2 自动降级成 p3，也不把“已修”写进报告就算清零。
- 不为让清单变绿去删条目或改 severity。
- 不一次加载两片：债务清完就换 `codist-supervisor`。
