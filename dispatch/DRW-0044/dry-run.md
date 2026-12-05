drawing_hash: 22a7b350a26cf3918fa40c47470cabace809030b51d812460d5b3e56ba2224b3
at: 2026-11-28T23:52:27+08:00
# 干跑记录：DRW-0044 rev1（单 fix-only 任务，3 个实现文件 + 8 个测试文件）

## 为什么出这张图

DRW-0043/T01 未改一行代码即报出规格冲突：它要求「同 ID 的 closed 与随后提交的合法 waived 取 waived」，
与已关闭的 D-28e341c7 F-02 及 	ests/test_review_debt_dispute_atomic.py:186-193（P2-0004）相反。
操作员裁定方案 B（永久修复优先于有时限豁免），但 DRW-0043/T01 的 expected 是冻结字段、原图无法改写，
因此另开本图承接九条；原图 T01 以 	ask.skipped(superseded) 交接，原图 T02（3 条预览 P2）继续在原图完成。

## 干跑发现与处置

| # | 干跑问题 | 处置 |
|---|---|---|
| 1 | E_TRACE_REQ_UNCOVERED / E_TRACE_AC_UNCOVERED：继承的 scope 还含 REQ-175 / AC-201，但本图没有预览任务 | scope 收为 REQ-169、REQ-174 与 AC-195、AC-200（与 T01 的 traces 一致） |
| 2 | E_AC_NOT_EXECUTED：AC-200 的 c1–c4 各有固定验收命令 | 保留 C-04 步骤原样跑 	ests.test_supervisor_wake（模块目标包含四条子用例），并把该文件登记为只读回归跑道 D-11 |
| 3 | E_AC_CASE_UNPROVEN（预判）：AC-195/c1–c3 与 AC-200/c1–c4 必须在 expect 里点名 | C-04 点名 AC-200/c1–c4，C-05 点名 AC-195/c1–c3 |
| 4 | 行数：eview_debt.py 1988 行棘轮零余量、eview_lenses.py 398 行 | 写进 D-02、done_when.fail 与缺口清单：先腾再增，不许为腾行删判据 |
| 5 | E_PLACEHOLDER_MISSING：rev1 缺占位 | 由注册脚本落 eviews/DRW-0044.rev1.placeholder.json |

## 我确认没问题的点

- 只有一个 ix-only 任务；没有新增 build 任务，没有改 milestone，没有动 ADR/层/边/technology。
- supervisor_wake.py、supervisor_preview.py、ledger_store.py 在禁改清单里；回归跑道文件一行不改。
- 终态口径按操作员裁决 B：两个方向都收敛为 closed，既有 P2-0004 断言与已关闭的 D-28e341c7 F-02 一条不动。