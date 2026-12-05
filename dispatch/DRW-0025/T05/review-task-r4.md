# 独立复审（第四轮）：DRW-0025 / T05 —— 只核 r3 的两条 P1

只读：不改文件、不跑测试、不写账本。中文。

`dispatch/DRW-0025/T05/review-r3.md` = `fail`（P0=0/P1=2/P2=0）。施工方（agy）已修，
处置在 `dispatch/DRW-0025/T05/report.md` 的「评审 R3 处置」，证据 `run/35..38-*.out`。

## 只核两条

1. **P1-1**：red 分支是否解析 `.out` 顶部 `actual_exit`，并与 `report.md` / `gates.log` / 收据**三方一致**；
   `actual_exit == 0`、缺失、重复是否一律 `red_evidence_missing` 而不推进。请核对反例用例真的存在。
2. **P1-2**：`proposal.decided` 是否用 `proposal_id` 回查 `proposal.raised` 的归属（本任务 → 暂停）；
   `grant.issued` 是否按自带 `task` 判归属（其它任务 → 放行）。请核对两条反例用例。

其余不再扩面。新引入问题只按同一判据记，引用不上标 `advisory`。

## 输出

分级正文 + 末尾：

```json
{"verdict": "pass|pass-with-notes|fail", "p0": 0, "p1": 0, "p2": 0, "p3": 0}
```
