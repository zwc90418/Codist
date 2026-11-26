# 自评审任务（R1）：REQ-169 队列激活投影至 `codist.next`

你正在对本仓 `dispatch/M9/QUEUE-PROJECTION` 按**裁定 R1**落地的改动做**只读代码评审**。

## 约束（必读）

- **只读，严禁修改任何文件，严禁运行测试套件（`unittest` / `pytest` / `gates.py` 会挂死）**。
- 只基于阅读源码、测试、`git diff` 与已落盘的证据文件（`dispatch/M9/QUEUE-PROJECTION/run/*.out`）给出严格评审。
- 必须明确给出 `P0 / P1 / P2 / P3` 计数（若为 0 请逐项写出 `P0: 0, P1: 0, P2: 0, P3: N`），每条 finding 附精确 `file:line`、根因与修复建议。

## 裁定 R1 规格（权威依据：`dispatch/M9/QUEUE-PROJECTION/ruling-1.md`）

1. `src/codist/next.py::_latest_drawing_for(events, milestone)`：
   - 扫描事件，维护三样东西：
     - `validated[id]`：该 id 最后一条 `drawing.validated` 的 payload；
     - `last_seq[id]`：该 id 的 `drawing.validated` 与 `drawing.activated` 中最晚那条的 `seq`（注意 `drawing.activated` 的 payload 是 `{"drawing": {"id": ..., "rev": ...}}`，无 `milestone`，不得拿它做 milestone 过滤）；
     - `closed`：所有 `drawing.closed` 的 `drawing_id`（同时在 `drawing.reopened` 时从 `closed` 中移除，与 `deferred_resume.DrawingContext` 一致）。
   - 候选集 = `validated` 里 `milestone` 命中的、且 `id` 不在 `closed` 里的图；取 `last_seq` 最大者，返回其 `validated` payload。
   - 候选集为空时，兜底返回 `milestone` 命中的最后一条 `drawing.validated`。
   - `milestone is None` 时不做 milestone 过滤。
   - 不新增 `facts["active_drawing"]` 键。
2. 写集限制：仅允许改动 `src/codist/next.py` 与 `tests/test_next_stage.py`；不许改动 `next_model.py`、`test_worker_entry.py`、`test_ledger_query.py`、`supervisor*.py`、`drawings/**`、`ledger/**`、`run/**`。
3. 行数棘轮：`src/codist/next.py` UTF-8 行数 ≤ 641（`arch/ratchet.json` 上限 641），`(Get-Content src/codist/next.py).Count` ≤ 641；压缩只删注释/空行，不删任何校验语句。

## 改动文件与检查清单

- `src/codist/next.py`（当前 UTF-8 641 行 / PowerShell `Get-Content` 639 行）：
  - 修改 `_latest_drawing_for`（L60–L86），引入 `validated` / `last_seq` / `closed` / `fallback` 与 `drawing.reopened` 清除。
  - 为保持 641 行上限，删除了 4 处 `#` 注释（原 L42–43、L372、L392、L583）与 6 处函数间双空行（共 12 行），未删除任何校验或逻辑语句。
- `tests/test_next_stage.py`（仅追加测试，不改任何既有断言）：
  - 新增 `test_closed_drawing_excluded_and_latest_event_unclosed_selected`（5 个 subTest：R1 序列、M9b 闭图晚注册场景、未闭激活优于晚注册未闭、无激活时排除闭图、reopened 重新进入候选集）。
  - 新增 `test_all_closed_drawings_fallback_to_last_validated_close_stage`（单图 closed 兜底派生 `close`）。

## 已落盘证据（供核对）

- `dispatch/M9/QUEUE-PROJECTION/run/01-c01-red.out`（先红：3 条子用例 FAIL）
- `dispatch/M9/QUEUE-PROJECTION/run/01-c01-green.out`（后绿：15 tests OK, exit=0）
- `dispatch/M9/QUEUE-PROJECTION/run/02-c02-targeted.out`（7 模块 79 tests OK, exit=0）
- `dispatch/M9/QUEUE-PROJECTION/run/02b-supervisor.out`（`test_supervisor_queue` + `test_supervisor_wake` 39 tests OK, exit=0）
- `dispatch/M9/QUEUE-PROJECTION/run/03-c03-real-ledger.out`（真实账本 head 474：`stage=dispatch`, `drawing.id=DRW-0027`, `pending_task=T01`, `has active_drawing key=False`）
- `dispatch/M9/QUEUE-PROJECTION/run/04-c04-gates.out`（13 门禁 `ALL GREEN`, exit=0）
- `dispatch/M9/QUEUE-PROJECTION/run/05-c05-full-suite.out`（3750 tests；3737 pass，3 skip；8 fail + 2 error 均为 HEAD `8e3f011` 写集外预存问题：`test_artifact_closure.py`/`test_change_dependency_e2e.py` 的 `E_DRY_RUN_OPEN`、`test_layers.py` 的 BOM/`test_ledger_query`、`test_plan_segments.py` 的 `test_ledger_query` 注释）
- `dispatch/M9/QUEUE-PROJECTION/run/06-c06-linecount.out`（`Get-Content Count: 639`, UTF-8 `splitlines`: `641`）

## 评审重点

请重点审查：
1. `_latest_drawing_for` 的所有边界条件：
   - 无 `seq` 或重复 `seq`、`seq` 类型为 `bool`、`revision` 类型为 `bool`；
   - `drawing.activated` 指向未注册或不同 milestone 的图、或缺失/非 dict `drawing` 字段；
   - `drawing.closed` / `drawing.reopened` 的先后顺序；
   - 四个调用点（`next.py` L333/L335/L337 与 `_preflight_authority` L495）的兼容性；
   - 兜底逻辑是否可能复活已闭图（例如存在其它未闭图时）或破坏全闭图的 `close`/`done` 派生。
2. 注释/空行压缩是否误删任何校验语句、docstring 或破坏 `enumerate_inventory`。
3. 新增测试是否存在假绿、遗漏断言或破坏既有断言。
4. 对照 `AGENTS.md` 架构纪律（M1 + R1–R22），特别是 R4/R11/R15/R22（确定性）。
