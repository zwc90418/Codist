# T02-claims 只读评审（r1）

你是只读评审者。**不要跑测试套件**（会挂死，也不在本轮范围）；只读文件、可以跑
`git diff` / `git status` / `git log` 这类只读命令。

评审对象在 `dispatch/PRE-M6/2026-11-12/T02-claims/`：

- `prompt.md`：任务合同（先读它，尤其是「裁定规矩」与自评审四问）。
- `refresh.py`：刷新脚本；重点看它是否按类改写、是否可复跑、是否会误伤
  `verdict`/`target`，以及旧回填条目的 `digest` 守卫是否真的能挡住“正文变了还刷摘要”。
- `judgments.tsv`：只列判定/target 变了的行。
- `req-claims.md`：17 条 `E_REQ_NO_CLAIM` 的 clause 正文 / 同段正文 / REQ statement 对照。
- `reread.md`：51 条被改形状条款的逐条重读记录。
- `proposal.md`：0 条 proposal，以及 REQ-106 的边界说明。
- `receipt.md`：收据与证据命令。
- `report.md`：一屏结论（如果还没生成，先跳过）。
- 数据改动：`reqdiscuss/codist/claims.json`（看 `git diff -- reqdiscuss/codist/claims.json`）。
- 判据与切分器（只读参考）：`src/codist/claims_check.py`、`src/codist/anchor_claims.py`、
  `src/codist/claims_store.py`、`prd/PRD-0001.md` 的 machine block。

请回答四个问题，并把发现按 P0/P1/P2/P3 分级：

1. `judgments.tsv` 里每条改判是否读得出正文依据？有没有「为了让 strict 变绿」硬指 target？
   特别核对 `review-reqs#09#c01/#c02` 删 `target=REQ-122` 是否成立，以及 17 条 REQ 的
   认领 clause 是否真的陈述了该 REQ（尤其 REQ-106 的 heading 载体）。
2. 有没有把仍在承载需求的条款降成 `out_of_scope`？有没有反过来把明显是复盘/背景的条款
   留在 `prd` 里（如果留了，说明为什么按合同允许）？
3. 刷新脚本是否可复跑？`--check` 是否真的不写盘？`--emit` 的 baseline 逻辑是否会在
   重复执行时误报/漏报？脚本会不会在没有人工判断的情况下改 `verdict`/`target`？
4. 17 条认领的 clause 正文与 REQ statement 是否一一对应？有没有“同一条 clause 被拿来
   认领多条 REQ”或“clause 与 statement 说的不是一件事”？

另外核对 `receipt.md` 的数字（171→0、104/50/17、836/467、51 条改动、2 条 target 变化）
是否与 `claims.json` 和脚本输出一致；发现数字对不上按 P1/P2 记。

输出格式（Markdown，中文）：

```
## 结论
（一句话：是否可接受）

## 发现
### P0
- `file:line` — 问题；为什么是 P0；建议怎么改
### P1
...
### P2
...
### P3
...

## 四问逐条回答
1. ...
2. ...
3. ...
4. ...

## 计数
P0: n / P1: n / P2: n / P3: n
```

不要改任何文件，不要 `git commit`。
