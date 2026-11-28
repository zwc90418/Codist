drawing_hash: 83572fe4acd58438b50c9f37d79c617ca03487d3d279c9f11bbcbff57b80cb2e
at: 2026-11-28T21:08:08+08:00
# 干跑记录：DRW-0041 rev1（单 repair 任务，2 个写集文件 + 1 个新建测试文件 + 2 条只读回归跑道）

## 为什么出这张图

`DRW-0029/T05` 第 1 轮跑满 3 轮评审后剩 2 条 P1。`F-07` 的根因在 `src/codist/supervisor_authority.py:183`
（`_effective_amend_budget` 只判 `capability_ref` 非空），而 T05 的声明集没有这个文件。
T05 想改图把它加进声明集，又被两道门夹死：新 revision 必须钉最新 PRD rev43，而 T01–T05 的 `traces.prd`
是冻结字段、钉在 rev40（`traces.prd` 又必须与顶层 prd 一致）——改图路走不通。
所以按 `DRW-0039` 的先例另开一张单任务 repair 图：先把权威预算读取函数修对，T05 下一轮再删掉
`_sanitize_overrides` 改写补丁，两个入口自然同源。

## 干跑发现与处置

| # | 干跑问题 | 处置 |
|---|---|---|
| 1 | 引用新测试方法时按 AST 找不到（red 探针尚未落地） | red 探针放进本图 created 的 `tests/test_supervisor_amend_budget.py`，red/green 步骤直接跑整模块 |
| 2 | `E_AC_CASE_UNPROVEN`：认领 AC-205 必须逐条点名 c1–c5 | `C-04` 步骤的 expect 逐条点名 `AC-205/c1`–`AC-205/c5`，并原样跑 converge 套件 |
| 3 | `E_CREATED_COVERAGE`：回归跑道引用了既有 converge/judge 测试 | 把两个测试文件登记成 deliverable（只读跑道，零改动），并在 declarations 里写明 |
| 4 | `E_PLACEHOLDER_MISSING` | 已落 `reviews/DRW-0041.rev1.placeholder.json` |
| 5 | 行数预算：`supervisor_authority.py` 已 400 行 | 写进 `done_when.fail` 与 `must_not`：先腾再增，不许为腾行删判据 |

## 我确认没问题的点

- 只有一个 `repair` 任务；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- `supervisor_converge.py`、`supervisor.py`、`supervisor_judge.py`、`supervisor_wake.py`、`.codist/agents.json` 都在禁改清单里；
  converge/judge 的测试文件只当回归跑道，一行不改。
- 判据只收紧预算读取、不放宽：有效 `operator@…` 仍抬高预算，无效串不再抬高。
