# 派工记录：DRW-0002 / T07

| 项 | 值 |
|---|---|
| 合同 | `drawings/DRW-0002.md` rev14（`953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`，账本 seq 60），钉 PRD-0001 rev11 |
| 任务 | T07「关系层与干跑门禁」（REQ-43/44，AC-59/60） |
| 前置 | T01–T06 已收口（`dispatch/DRW-0002/T06/review.md`），**702 tests OK / 0 skip** |
| 派工时 HEAD | `3ba7662` |
| 任务书 | `dispatch/DRW-0002/T07/prompt.md` |
| DSH 会话 | `session-3d735903-22e9-4b39-9e1c-ef5ab1341a04`（同一 worker，T06 收工后继续） |
| 派工时间 | 2026-10-24 23:25 +08 |

## 写权限（任务书 §3）

- `authority_of` → `drawing_relations#check_relations`：新建 `src/codist/drawing_relations.py`。
- `created` → 六份夹具 `tests/fixtures/relations/*.md` + `tests/test_drawing_relations.py`。
- 禁止：`drawings/**`、`prd/**`、`ledger/**`、`reqdiscuss/**`、`dispatch/DRW-0002/dry-run.md`、`drawing.py`、`drawing_schema.py`、`drawing_checks.py`、`drawing_codes.py`、`prd_revision.py`、`ownership.py`、`declarations.py`、`checklist.py`、`decision.py`、`docs/**`、共享夹具、别的任务文件。

## 期望的 C 表（合同原文）

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_drawing_relations` | 0 |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-03 | `{python} -m codist.drawing check tests/fixtures/relations/step-uses-later-entrypoint.md` | 2（首行 `E_STEP_USES_LATER_ENTRYPOINT`） |
| C-04 | `{python} -m codist.drawing check tests/fixtures/relations/baseline-without-mustnot.md` | 2（首行 `E_BASELINE_MUST_NOT`） |
| C-05 | `{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md` | 2（首行 `E_MILESTONE_NOT_READY`） |
| C-06 | `{python} -m unittest tests.test_drawing_contract` | 0 |

## 督导额外钉的口径（任务书 §5）

- 入口签名 = 模块名 + 第一个非选项 token；步骤 cmd 签名相等即算使用；依赖闭包 = `depends_on` 传递 + `task_accepted(T<n>)` 传递。
- 模块触达 = 模块 id 出现在某条 wiring 的 `from`/`to` 的 `module#attr` 左半。
- 干跑记录：缺口 = 标题含「缺口」/`gap` 段落里的编号行；处置 = 表头含「处置」/`disposition` 的表格；首注册额外要求正文含 `rev<revision>` 或本稿 hash 前 8 位。
- baseline：`must_not` 必须含「不得改实现」，`deliverables` 不许有 `kind: "command"`。
- 本图与 `DRW-0001` 都不许被自判红；夹具撞不上目标码就改夹具，不许放宽判据。

## 已知风险

- 六份夹具要在**默认 root（仓库根）**下走到对应判据，必须过结构/id/版本与前三项检查器；装配不上就写 `proposal`。
- 干跑门禁会让 rev15 的首次注册依赖一份新的 `dispatch/DRW-0002/dry-run.md` 记录（归 R15 批次，不在本任务）。
