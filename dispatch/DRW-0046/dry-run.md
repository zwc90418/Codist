drawing_hash: 48a2b2d54f006700d81dc752d39904ddf57681e5efdd3b674031eecbd2c9b5cd
at: 2026-11-29T04:50:00+08:00
# 干跑记录：DRW-0046 rev1（单 fix-only 任务：评审/债务/透镜 8 条 P2 的引脚对齐后继版）

## 为什么出这张图

`DRW-0044` 是 M9 收口班排定的第三张修复图（`DRW-0043/T01` 的升格版），但它在 PRD rev44/47 与 ARCH rev48
之前注册，引脚停在 `(PRD rev43, ARCH rev47)`。督导的引脚判据要求图纸引脚与当前权威版本完全一致，
因此它无法激活。这一次不改它的任务与禁写集，只把权威引脚对齐到 `(PRD rev47, ARCH rev48)`，
并以 `DRW-0046` 作为承接版本；`DRW-0044` 保持未激活，不重复施工。

这 8 条 P2 是收口检查里最老的一批债（`D-24d8b225 F-05/F-06`、`D-ceeceaf8 F-32-01/02/03`、
`D-c8f3d106 F-01`、`D-5c37a92c F-01/F-02`），M9 收口要求它们全部关闭。

## 干跑发现与处置

| # | 干跑问题 | 处置 |
|---|---|---|
| 1 | `DRW-0044` 引脚 `(PRD rev43, ARCH rev47)` 与当前权威 `(PRD rev47, ARCH rev48)` 不一致，激活即停 | 以本图承接：任务块、步、交付物、禁写集逐字沿用，只换 `drawing_id`、`revision` 与两处引脚；`DRW-0044` 不激活 |
| 2 | 任务 `traces.prd` 仍是 `rev43`，与顶层引脚不一致（`E_PRD_HASH_MISMATCH`） | 把任务 `traces.prd` 同步到 `rev47` 与同一哈希 |
| 3 | 草稿缺 `confirmation`（`E_CONFIRMATION_MISSING`） | 走注册流水线代签：`by=supervisor`、带 `capability_ref` 与 `drawing_hash` |
| 4 | 草稿缺 `reviews/DRW-0046.rev1.placeholder.json`（`E_PLACEHOLDER_MISSING`） | 注册流水线落占位评审，收口前补 `@2` 报告 |
| 5 | 冲击锥 `(43,47)->(47,48)` | 已在 `arch/impacts/PRD-0001.rev47__ARCH-0001.rev48.json` 落盘且 `complete`，本图直接引用，不新增锥 |
| 6 | 行数预算：`review.py`、`review_debt.py`、`review_lenses.py` 都在棘轮上限内 | 任务步里写死「先腾后增」；三个文件都不许突破既有上限 |
| 7 | 8 条 P2 的复现路径 | 每条在评审记录里都有 `reproduction`；红步要求逐条先写能复现现状的用例，红证落到任务目录的 `run/` 下 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务，没有新增 build 任务、没有改里程碑、没有动 ADR/层/边/technology。
- 禁改清单（`supervisor_wake.py`、`ledger_store.py`、`.codist/agents.json`）不在写入范围内；回归跑道
  （`test_supervisor_wake`、`test_ledger_query`、`test_m6_review`、`test_p2_debt_concurrency`）声明为只跑不改。
- 认领仍是 `REQ-169` / `REQ-174`、`AC-195` / `AC-200`，与 `DRW-0044` 相同；没有新增 REQ/AC，也没有改判据。
- 通道组、模型、rubric 的来源不变；本图不引入第二套选组逻辑。
