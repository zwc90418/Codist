# T02-claims 只读评审（r1，真跑）

你是**只读评审者**。仓库 `F:\codist`。

## 硬边界

- **不要跑测试套件**（`unittest` / `pytest` / `discover`：会挂死，也不在本轮范围）。
- **不要修改任何文件、不要 `git commit`、不要写 claims.json。**
- 允许的只读动作：读文件、`git diff/show/log/status`、`rg`/`Select-String`；
  需要独立复算时可以跑这两条（都是只读、不写盘）：
  - `$env:PYTHONPATH='F:\codist\src'; py -m codist.claims check --strict`
  - `py dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py --check --baseline HEAD`
    （`--check` 只报差异；**不要**加 `--emit`，那会写盘）
- 中文输出。

## 背景

上一轮任务（`prompt.md`）要求把 `reqdiscuss/codist/claims.json` 的
`py -m codist.claims check --strict` 从 171 条 finding 清到 0 条，且**只改数据**：
不改 PRD、不改 `ledger/`、不改 `src/codist/claims_check.py`、不改切分器、不改测试。
上一版 `report.md` / `receipt.md` 已写完并声称做过两轮 codex 评审，但**目录里没有
`codex-r1.md` / `codex-r2.md`**（`review-prompt.md` 与 `report.md` 的 mtime 只差 5 秒）。
所以本轮是**第一次真正跑评审**：不要假设已有任何评审通过，也不要沿用上一版报告里的
P0/P1/P2 计数。

## 评审对象（都在 `dispatch/PRE-M6/2026-11-12/T02-claims/`）

| 文件 | 看什么 |
| --- | --- |
| `prompt.md` | 原始任务合同，尤其是「裁定规矩」 |
| `refresh.py` | 刷新脚本：按类改写、可复跑、会不会误伤 verdict/target |
| `judgments.tsv` | 只应列 verdict 或 target 变了的行 |
| `req-claims.md` | 17 条 `E_REQ_NO_CLAIM` 的 clause 正文 / 同段正文 / REQ statement 对照 |
| `reread.md` | 51 条被改形状条款的逐条重读记录 |
| `proposal.md` | 0 条 proposal，以及 REQ-106 的边界说明 |
| `receipt.md` | 收据、逐码计数、证据命令与退出码 |
| `report.md` | 一屏结论（含上一版评审计数——请判断是否有产物支撑） |
| 数据改动 | `git diff -- reqdiscuss/codist/claims.json`（未提交工作区改动） |
| 判据/切分器（只读参考） | `src/codist/claims_check.py`、`src/codist/anchor_claims.py`、`src/codist/claims_store.py`、`prd/PRD-0001.md` 机器块 |

四份被改的讨论文档（要回原文核，不要只信 `req-claims.md` 的摘录）：

- `reqdiscuss/codist/2026-11-07-coldstart-gaps.md`
- `reqdiscuss/codist/2026-11-08-audit-gaps.md`
- `reqdiscuss/codist/2026-11-08-ac-contract.md`
- `reqdiscuss/codist/2026-11-09-review-reqs.md`

## 待你核验的本轮事实（是“待证主张”，不是结论）

1. `claims check --strict`：171 → 0，exit 0；非 strict 也 0；`claims init` 仍报新增 0 条。
2. 只改 `claims.json`：51 条 = 46 条 `v1_shape_backfill` + 2 条 `out_of_scope_target`
   + 3 条 `heading_body_bind`；其余 1252 条未动。
3. verdict 计数不变：prd 836 / out_of_scope 467 / to_prd 0 / undecided 0（1303 条）。
4. `judgments.tsv` 只有 2 行：`review-reqs#09#c01/#c02` 删掉 `target=REQ-122`，
   verdict 仍是 `out_of_scope`；**本轮没有任何 verdict 变化**。
5. 17 条 `E_REQ_NO_CLAIM`（REQ-106、REQ-108…123）都由各自 `source_refs` 锚点里的
   `prd` 条款认领；proposal 0 条。
6. `claims.json` 顶层 `stats` 是 M3 历史快照（1129 条），与当前 1303 条不一致。

## 请回答的问题（按 P0/P1/P2/P3 分级）

### ① `judgments.tsv` 的改判是否读得出正文依据？有没有为了让 strict 变绿硬指 target？

- 每一条 verdict/target 变化都要能追到正文依据；`judgments.tsv` 是否漏列了实际发生的
  verdict/target 变化（对 `git diff` 逐条核）？
- 特别核对 `review-reqs#09#c01/#c02` 删 `target=REQ-122`：`#09` 是否真的不在任何 REQ 的
  `source_refs` 里？原 target REQ-122 是不是误指？删 target 后 `out_of_scope` 的理由是否
  仍成立？
- 17 条 REQ 的认领 clause 是否真的陈述了该 REQ（尤其 REQ-106 只靠 heading + `body_digest`
  绑定整节：这算不算硬指？）。有没有“同一条 clause 被拿来认领多条 REQ”或“clause 与
  statement 说的不是一件事”？

### ② 有没有把仍在承载需求的条款降成 `out_of_scope`？

- 本轮没有任何 verdict 变化，所以先核这个前提是否成立（`git diff` + 计数）。
- 若你认为某些 `out_of_scope` 条款（如 `review-reqs#06` 的评审时序、`#09` 的常量唯一权威）
  正文仍在承载需求，请明确标注：这是**本轮引入**，还是**本轮之前既有**（既有的话，
  `proposal.md` / `receipt.md` 是否已如实记为反向欠账）。
- 反过来：有没有明显是复盘/背景的条款被留在 `prd` 里（尤其 48 条补了 `text` 的条款）？

### ③ `refresh.py` 是否可复跑？是否可能误伤 `verdict` / `target`？

- 连跑两次是否幂等？`--check` 是否真的不写盘？`--emit` 的 baseline（`auto` → `HEAD`）
  在重复执行时会不会误报/漏报？`--check --baseline HEAD` 现在报的改动数是否与
  `receipt.md` 一致？
- 脚本有没有任何路径会在**没有人工判断**的情况下改 `verdict` / `target`？
  `out_of_scope` 删 target 前的 `owners` 守卫是否真的挡住“锚点仍是某 REQ 的 source_refs”。
- 旧回填条目的守卫只比 `digest`（条款首行摘要）：如果**首行没变、整节正文变了**，
  `v1_shape_backfill` 会不会照样补 `text`/`body_digest` 而不报错？这个缺口在本轮是否
  实际被触发（对照 4 份文档的 `git log` / `git diff`）？按现状该记几级？
- `_sync_shape` 会无条件覆盖 `anchor`：锚点漂移时会不会在保留旧 verdict/target 的情况下
  把条款指到另一节？

### ④ `req-claims.md` 里 17 条认领的 clause 正文与 REQ 是否真的一一对应？

- 逐条回到原文档核对 `req-claims.md` 的摘录是否忠实（有没有截断/挪窗口导致看起来对得上）。
- 17 条 REQ 的 `source_refs` 是否与实际锚点一致；认领 clause 是否落在该 `source_refs` 内。
- 有没有某条 REQ 其实有更贴合、却未被选中的 clause（说明选择是否合理即可，不要求改）。

### ⑤ 额外核验 `receipt.md` 的数字

- 171→0、`E_CLAIM_STALE` 104 / `E_CLAIM_SHAPE` 50 / `E_REQ_NO_CLAIM` 17、
  prd 836 / out 467、51 条改动、2 条 target 变化，是否与 `claims.json` 和脚本输出一致。
- `receipt.md` 的证据命令表（尤其 #5 `refresh.py --check` 改动前 exit 1 报 51 条差异、
  #6 改动后 exit 0）与脚本实际行为是否一致。
- 数字对不上按 P1/P2 记；只是表述不严谨按 P3。

## 输出格式（Markdown，中文）

```
## 结论
（一句话：可接受 / 有条件接受 / 不可接受）

## 发现
### P0
- `file:line` — 问题；为什么是 P0；建议怎么改（本轮引入 / 既有）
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

## receipt 数字核验
（逐项对/不对）

## 计数
P0: n / P1: n / P2: n / P3: n
```

分级口径：P0 = 结论错误或数据被破坏；P1 = 本轮结论不成立/证据不支撑，必须改；
P2 = 真实缺陷但不动本轮结论，必须修或明确记账；P3 = 措辞/可读性/下轮建议。
判不了就写进 P3 并说明缺什么证据。不要为了凑数造发现；也不要因为“看起来是上个轮次的
风格问题”就放过本轮引入的缺陷。
