# proposal.md — 未被任何条款承载的 REQ

**本轮 0 条。**

17 条 `E_REQ_NO_CLAIM`（REQ-106、REQ-108…123）都在各自 `source_refs` 锚点里找到了
真正陈述它的 clause，判定为 `prd` + `target=<该 REQ>`；逐条原文对照见
`req-claims.md`。没有需要“补讨论/补 PRD”才能认领的 REQ。

## 边界案例（已认领，但值得下一轮补正文）

**REQ-106 `claims init --write` 增量合并**（`source_refs` =
`codist/2026-11-07-coldstart-gaps#07`）

- 认领条款：`codist/2026-11-07-coldstart-gaps#07#c01`，kind=`heading`，
  标题「新 M5 的范围：从一个空目录走到第一张图纸」。
- 该标题条款用 `body_digest` 绑定整节正文；节内「范围八项」第 5 项写的是
  「`claims init` 增量合并」，所以锚点确实在陈述这条需求。
- 但正文只点名了能力，没有展开「既有 verdict/摘要原样保留、重复执行幂等、
  只有 `--reset` 重建」这些判据；这些细节是 PRD statement 的细化。
- **为什么不新增一条 clause**：本轮的硬目标是 `claims init` 仍报「新增 0 条」，
  新增 clause 会破坏该幂等；同时 strict 又要求 REQ-106 有 `prd` 载体。两者夹住后，
  唯一现成载体就是这个 heading + `body_digest`（切分器对“只有标题/无可切条款”的节
  的既定 fallback），不是为了让 strict 变绿而硬指一个别的 REQ。
- 建议（不阻塞本轮）：下一次需求讨论补一小节把增量合并的三条判据写开，
  让 REQ-106 不再只靠标题+整节绑定认领。

## 反向欠账（有正文、但没有对应 REQ）

`2026-11-09-review-reqs#06`（评审早于注册的通用规则）与 `#09`（同一常量唯一权威）
是**升版候选**：文件自己声明「这些条目当前不进 PRD」，PRD 里也没有对应 REQ。
两条保持 `out_of_scope` 并保留理由；`#09` 原先误指 REQ-122（wiring），已按
strict 的 `out_of_scope` 形状删掉 target。不是本轮要补的 proposal。
