# T02-claims 收据：`claims check --strict` 归零

## 结论

`py -m codist.claims check --strict` 从 **171 条 finding / exit 2** 降到 **0 条 / exit 0**。
非 strict `check` 仍 exit 0；`claims init --project reqdiscuss/codist` 仍报「新增 0 条，保留
1303 条」；11 个 claims 测试与全量套件均通过。只改了 `reqdiscuss/codist/claims.json`，
没有改 PRD、ledger、`requires`/`documents`、判据或切分器。

**本轮没有需要补 PRD 的 REQ：proposal 0 条。** 17 条 `E_REQ_NO_CLAIM` 都在各自
`source_refs` 锚点里找到了陈述它的 clause；逐条原文对照见 `req-claims.md`。

## 171 → 0 逐码计数

| code | before | after | 说明 |
| --- | ---: | ---: | --- |
| `E_CLAIM_STALE` | 104 | 0 | 48 条缺 `full_digest` + 48 条缺 `section_digest` + 8 条缺 `body_digest`（同一条可命中多项） |
| `E_CLAIM_SHAPE` | 50 | 0 | 48 条 `kind=None`（37 sentence / 6 bullet / 5 heading）+ 2 条 `out_of_scope` 带 target |
| `E_REQ_NO_CLAIM` | 17 | 0 | REQ-106、REQ-108…123 |
| **合计** | **171** | **0** | |

## 改了什么：51 条，按类

| 类别 | 条数 | 动作 |
| --- | ---: | --- |
| `v1_shape_backfill` | 46 | M3 部分回填只写了 `digest`；补 `text` / `kind` / `full_digest` / `section_digest`，其中 5 条 heading 另补 `body_digest` |
| `out_of_scope_target` | 2 | `review-reqs#09#c01/#c02` 的 `out_of_scope` 删掉误指的 `target=REQ-122`；同一批也补了形状字段 |
| `heading_body_bind` | 3 | `coldstart-gaps#05/#07/#08` 的 heading 补 `body_digest`，绑定整节正文 |
| 未改动 | 1252 | — |

- **没有改任何 `verdict`**：51 条里 34 条 prd 仍是原 target，17 条 out_of_scope 仍
  out_of_scope（34 + 17 = 51）。
- 唯一的目标级变化就是上表 2 条 `out_of_scope` 的 target 被删（见 `judgments.tsv`）。
- 旧回填条目在补 `text` 前强制校验：`旧 digest == 切分器当前 digest`；不相等脚本拒绝写入。
  51 条全部通过该证明，因此没有“为了让 strict 变绿”而猜正文。

## 改动前后 verdict 统计

| verdict | before | after | Δ |
| --- | ---: | ---: | ---: |
| `prd` | 836 | 836 | 0 |
| `out_of_scope` | 467 | 467 | 0 |
| `to_prd` | 0 | 0 | 0 |
| `undecided` | 0 | 0 | 0 |
| **合计** | **1303** | **1303** | **0** |

判定计数没有变化，所以 `judgments.tsv` 只有 2 行 target 变化——这与上表逐条对得上：
17 条 REQ 的认领条款本来就是 `prd` + 正确 `target`，只是摘要 stale 没被 strict 计入；
刷新摘要后它们开始计数，判定对象本身没有变，故不进 `judgments.tsv`。

> `claims.json` 顶层的 `stats` 是 M3 回填时的历史快照：`stats.clauses=1203`，
> 其 `stats.verdicts` 分项之和为 1129（prd 697 / out 432），与当前 1303 条不一致；
> 它不是门禁输入，本轮按“只修判定数据”未重算。上表与 `judgments.tsv` 的统计直接由
> `claims` 计算，不读 `stats`。

## 17 条 REQ 的认领

逐条把 PRD machine block 的 `source_refs`、clause 正文、同段/整节正文、REQ statement
并排放在 `req-claims.md`（各 ≤200 字）。17 条全部为 `prd` + `target=<该 REQ>`，
没有硬指：若某条 REQ 在正文里确实没有承载条款，会进 `proposal.md`；本轮 proposal 为 0。

唯一需要说明的边界案例是 **REQ-106**：它由 `coldstart-gaps#07#c01` 这个 heading 认领，
标题本身是「新 M5 的范围」，靠 `body_digest` 绑定整节；节内「范围八项」第 5 项写的是
「`claims init` 增量合并」。这是切分器对“只有标题/无可切条款的节”的既定载体，不是硬指；
判据细节在 PRD statement 里。`proposal.md` 已记下建议：下一轮补一小节把三条判据写开。

## 证据命令与退出码

| # | 命令 | 退出码 | 结果 |
| ---: | --- | ---: | --- |
| 1 | `py -m codist.claims check --strict`（改动前） | **2** | 171 findings |
| 2 | `py -m codist.claims check --strict`（改动后） | **0** | 0 findings |
| 3 | `py -m codist.claims check`（改动前后） | **0 / 0** | 非 strict 一直通过 |
| 4 | `py -m codist.claims init --project reqdiscuss/codist` | **0** | 新增 0 条，保留 1303 条 |
| 5 | `py dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py --check`（改动前） | **1** | 报 51 条差异 |
| 6 | 同上（改动后） | **0** | 无差异，可复跑 |
| 7 | `py dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py --emit` | **0** | 报告 171→0，不重复写盘 |
| 8 | `py -m unittest <11 个 claims 测试>` | **0** | 153 tests OK |
| 9 | `py -m unittest discover -s tests -t .` | **0** | **2497 tests OK，0 failures** |
| 10 | `py -m unittest tests.test_review_record` | **0** | 14 tests OK（含原既有失败项） |
| 11 | `py -m codist.sources check` | **0** | 全部章节都有判定 |
| 12 | `py -m py_compile .../refresh.py` + `git diff --check` | **0 / 0** | — |

> 注：CLI 对 findings 的退出码是 **2** 不是 1（`codist/claims.py` 末尾
> `return 0 if not findings else 2`）。督导给的“exit 1”是口径差异，不是本轮引入的。

## 与督导前提不符的两点（实测）

1. **“约 48 条正文确实改过”不成立。** 4 份文档自它们各自被引入的提交起逐字未变：
   - `git diff 1fec6a7 -- reqdiscuss/codist/2026-11-07-coldstart-gaps.md` → 空
   - `git diff 89ee2e8 -- reqdiscuss/codist/2026-11-08-audit-gaps.md` → 空
   - `git diff d3490d2 -- reqdiscuss/codist/2026-11-08-ac-contract.md` → 空
   - `git diff 8112703 -- reqdiscuss/codist/2026-11-09-review-reqs.md` → 空

   48 条不是“正文被重写”，是 M3 的部分回填只写了 `digest`/`target`/`verdict`，
   缺 `text`/`kind`/`full_digest`/`section_digest`。它们与文档是在同一提交里引入的
   （`git log -S '<claim id>' -- claims.json` 可核）。仍然按督导要求逐条重读了当前正文，
   结论在 `reread.md`。
2. **全量套件基线比督导给的新。** 督导基线是 2494 条 + 1 条既有失败；当前分支已含
   `e55671b`（“rev17 评审记录夹具按图自身 pin 过滤（既有失败归零）”），实测 2497 条全过。
   本轮没有新增失败，也没有去动那条测试；它现在是绿的。

## 自评审的处理

r1：

| 级别 | 发现 | 处理 |
| --- | --- | --- |
| P1 | 旧回填只校验首行 `digest`，续行变化可能被静默刷新 | **已修**：① 对缺 `text`/`full_digest`/`section_digest`/`body_digest` 的条目，从文档引入提交（`1fec6a7` / `89ee2e8` / `d3490d2` / `8112703`）取同一 clause，逐字对比首行、续行、整节正文；任一不一致就拒绝写入。② 对已经完整的条目，首行相同但 `full_digest`/`section_digest`/`body_digest` 漂移时直接拒绝，不再机械刷新。 |
| P1 | REQ-106 的 heading 本身没有展开增量合并判据 | **保持并登记**：本轮不能新增 clause（`init` 必须仍报新增 0），strict 又要求有载体；唯一现成载体是 heading + `body_digest` 的整节绑定。已在 `proposal.md` 写明约束与下轮补正文建议，没有改指别的 REQ。r2 已接受该边界记录。 |
| P2 | baseline 读取失败退回当前文件，可能漏报 | **已修**：显式 baseline（`HEAD` 或路径）读不到时失败关闭，不再用当前文件冒充基线。 |
| P2 | `ac-contract#04#c01`（复盘）、`audit-gaps#05#c01`（现状）仍是 `prd` | **保持**：两条锚点分别是 REQ-114 / REQ-111 的 `source_refs`；合同规定“锚点是任何 REQ 的 source_refs 时不许降级”。同锚点的 c02 才是规范性条款，REQ 覆盖不依赖这两条。r2 已撤回该降级建议。 |

r2：

| 级别 | 发现 | 处理 |
| --- | --- | --- |
| P1 | `report.md` 在 r2 结果出来前就宣告 r1/r2 完成、最终全 0 | **已修**：`report.md` 改为按轮次记录；r3 结果出来后再写最终计数。 |
| P2 | `--check` 用 `baseline → proposed` 算退出码；指定有效 baseline 时可能把“当前文件仍缺字段”报成无差异 | **已修**：新增 `pending = current → proposed`；`--check` 的退出码只看 `pending`，报告同时显示“当前待修”和“相对 baseline 的历史差异”。 |
| P2 | 收据写“48 条 prd + 13 条 out_of_scope”、且把 `stats` 说成 1129 条 | **已修**：实际 51 条 = 34 prd + 17 out_of_scope；`stats.clauses=1203`，其 verdict 分项之和才是 1129（prd 697 / out 432）。 |

r3（复审 r2 修复，`codex-r3.md`）：**P0 0 / P1 0 / P2 0 / P3 0，结论「可接受」**；
逐项确认 r2 的 P1/P2 已修，`pending`（当前待修/退出码/是否写盘）与 `changes`
（历史差异报告）分工清楚，`--emit --check` 同时给出时仍在写盘前返回。无新发现，故不跑 r4。

## 未能证明 / 剩余风险

- **无法证明 M3 回填当时的“本意”**：只能证明当前文档与引入提交逐字一致，以及旧
  `digest` 与当前首行一致。若当时另有一份未提交草稿，git 里看不到。
- **REQ-106 的载体强度**是判断：heading + `body_digest` 绑定整节，节内只点名能力、
  未展开判据。按 strict 的既定切分规则成立；已在 `proposal.md` 记为下轮补正文建议。
- **`review-reqs#09` 删 target 的依据**是“该锚点不在任何 REQ 的 `source_refs` 里”，
  脚本会强制检查；但“常量唯一权威”将来若立 REQ，需要重新给这两条写 target。
- 自评审为 codex 只读评审（`codex-r1.md` / `codex-r2.md` / `codex-r3.md`），评审者未跑
  测试套件；三轮计数与最终结论见 `report.md`。
