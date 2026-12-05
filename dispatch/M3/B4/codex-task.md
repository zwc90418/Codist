# B4 codex 只读复核：DRW-0012 变更与依赖（amend / 冻结 / scope / 跨图 / skip-resume）

你是只读评审。仓库 `F:\codist`（Python 3.12；`$env:PYTHONPATH='F:\codist\src'`）。
**不要改任何文件、不要写账本、不要跑会写盘的命令**（`codist.drawing amend` / `close` /
`reopen` 会写盘，只能读代码与跑 `unittest`、`check --stage list`）。

## 评审对象

图纸 `drawings/DRW-0012.md`（已注册 rev1）的 T01–T06。对应 PRD-0001 rev17 的
REQ-34 / 35 / 36 / 38 / 40 与 AC-44 / 50 / 51 / 52 / 53 / 56。

本轮改动（只允许这些路径被改）：

- `src/codist/drawing.py`：`amend` 子命令、差集门编排、`_amend_commit` 原子提交、
  `load_cross_drawings`、`_frozen_tasks`、`revision_delta`；
- `src/codist/drawing_schema.py`：`scope_change{removed_refs[]}` 结构、`dependency_ref`、
  `accepted_freeze`、`scope_delta`、`amend_delta`；
- `src/codist/drawing_registry.py`：`prior_revision`（可信上一版）、`merged_registry`、
  `registry_bytes`；
- `src/codist/drawing_graph.py`：`check_cross_dependency`（跨图目标/全局环）、
  `check_skipped_dependency`；
- `src/codist/plan_model.py`：`fold_skips`、`retarget`、`dependency_met`、`ready_tasks`；
- `src/codist/ledger_core.py`：`task.resumed` 进闭集、skip/resume payload 形状、
  `drawing.validated` 的可选 `reason` / `scope_change`；
- `src/codist/drawing_checks.py`：把跨图/skip 判定接进 `run_checks`；
- `src/codist/drawing_codes.py` + `docs/DRAWING-CODES.md` §8.18：五个新码；
- 测试：`tests/test_task_freeze.py`、`tests/test_scope_change_log.py`、
  `tests/test_multi_drawing.py`、`tests/test_drawing_amend.py`、`tests/test_skip_resume.py`、
  `tests/test_change_dependency_e2e.py`、`tests/change_support.py`、
  `tests/fixtures/{amend-cycle,scope-change,multi-drawing,skip-resume,task-freeze}/`；
- `dispatch/M3/B4/build-fixtures.py`、`dispatch/DRW-0012/T06/receipt.md`。

## 必须核对的点

1. **冻结（AC-44）**：`accepted_freeze` 是否真的覆盖“删任务 / 换 id / 改 traces / 改
   expected / 改 done_when.evidence”，是否误伤未派发任务；冻结集合是否包含
   `task.activated` / `task.completed` / `task.accepted` / `dispatch.requested`。
2. **不做半写**：`revision_delta` 与 `amend` 的拒绝路径是否在 `_commit` / `_amend_commit`
   之前；`_amend_commit` 的“临时产物 + 临时 registry → 事件 → 原子替换”是否有残留
   `.tmp`、是否可能留下“事件已写但产物没写”的不可恢复状态。
3. **scope（AC-52）**：`scope_delta` 的差集定义、`removed_refs` 四段校验、旧任务仍认领
   已移出条目时的 `E_SCOPE_FROZEN`；`scope_change` 是否被误算进当前 scope 覆盖；
   `drawing.validated.scope_change` 的形状是否与 ledger_core 的闭集一致。
4. **跨图（AC-53）**：`dependency_ref` 形状、未知图/未知任务/自引用、全局环是否会把
   别的图之间的环算到本图头上、`load_cross_drawings` 是否只收可信（账本核过）的图。
5. **amend（AC-50/51）**：`--of` 是否严格绑定 `revision-1`；repair 是否只允许
   `repair`/`fix-only`；scope/milestone 变化是否 `E_SCOPE_FROZEN`；repair 是否误写
   `scope_change`；`check_file` 的差集门与 `register_check` 的顺序是否会让某类拒绝被掩盖。
6. **skip/resume（AC-56）**：`superseded` 不可复活、`deferred` 可回 pending、
   `task.resumed` payload 形状是否会被旧事件误伤、`E_DEPEND_SKIPPED` 是否在
   “superseded 已自动改指到真实任务”时误报。
7. **不回归**：`drawing@6` 语义、既有 payload 字节（`codist/drawing-json@1`）、
   `docs/DRAWING-CODES.md` 与常量逐行一致、`tests.test_drawing_contract` /
   `tests.test_check_registry` / `tests.test_artifact_closure` 是否被改动影响。
8. **测试诚实性**：正例/反例是否真跑入口、夹具是否只写临时根、有没有把人工 AC
   写成机器通过、有没有放宽既有断言（`tests/test_ledger_core_closure.py` 只加了
   `task.resumed` 这一条闭集变化，请判它是否合理）。

## 已知、不要重复报的两件事

- `docs/capability-baseline.json` 按派工硬约束**不是本会话改的**，因此
  `tests.test_code_capability_trace.BaselineMatchesEnumerationTest` 仍红；新增能力清单见
  `dispatch/DRW-0012/T06/receipt.md` 第 4 节，由督导补基线。请只判“清单是否完整/正确”。
- `drawings/DRW-0012.md` 的 wiring `negative` 里写的 `expect_exit` 是 3，而本轮观测到的
  block 拒绝是 2（`is_blocking` → 退出 2，与 `drawing.py` 的全局退出码契约一致）。
  请判这是否需要施工会话处理（图纸已注册、本会话不得改 `drawings/**`）。

## 输出格式

按 `P0 / P1 / P2` 分级，每条给：`文件:行`、问题、为什么是问题、建议改法、复现命令
（只读命令）。没有问题的类别写“无”。最后给一句总评：是否可以交督导验收。
