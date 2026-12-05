# 二轮只读自评审任务（R1 / review-r2）：REQ-169 队列激活投影至 `codist.next`

你正在对 `dispatch/M9/QUEUE-PROJECTION` 按**裁定 R1**修改后的最终代码做**二轮只读复审**（前轮评审见 `dispatch/M9/QUEUE-PROJECTION/review-r1.md`）。

## 约束（必读）

- **只读，严禁修改任何文件，严禁运行测试套件（`unittest` / `pytest` / `gates.py` 会挂死）**。
- 必须明确给出 `P0 / P1 / P2 / P3` 计数（若为 0 请逐项写出 `P0: 0, P1: 0, P2: 0, P3: N`），每条 finding 附精确 `file:line`、根因与修复建议。
- 请把**本单代码/测试本身的问题**与**写集外 HEAD 基线问题（C-05）**分开核对清楚，说明本单代码与测试是否还有任何 P0/P1/P2/P3，以及 C-05 是否已通过同环境 HEAD 对照证明零回归且应走“写集外基线豁免 / 独立修复单”而不是由本单越界修改。

## 针对 `review-r1.md` 全部意见的逐条落实

1. **R1-P2 #1（`src/codist/next.py:75`：未注册 `(id, rev)` 的 `drawing.activated` 不得更新排序）**：
   - 已修：在 `_latest_drawing_for` 维护 `registered: set[tuple[str, int]]`，仅在 `drawing.validated` 时登记 `(did, rev)`；`drawing.activated` 仅当 `isinstance(did, str) and type(rev) is int and (did, rev) in registered` 时更新 `last_seq[did]`。选中后仍按 R1 返回该 ID 最新的 `validated[did]` payload。
   - 已补测试：`tests/test_next_stage.py` `unregistered_revision_activation_is_ignored`（`A@1` → `B@1` → `activated A@2` ⇒ 仍选 `B@1`）。
2. **R1-P2 #2（`src/codist/next.py:65`：事件角色校验与 `_current_task` 统一）**：
   - 已修：`_latest_drawing_for` 入口按 `isinstance(actor, Mapping) and actor.get("role") in ledger_core.allowed_roles(str(kind))` 过滤，与 `_current_task`（`next.py:304`）复用同一角色规则，无权角色的 `validated/activated/closed/reopened` 均被忽略。
   - 已补测试：`tests/test_next_stage.py` `unauthorized_actor_events_do_not_change_selection` 与 `unauthorized_reopen_does_not_revive_closed_drawing`。
3. **R1-P3 #1（`tests/test_next_stage.py:390`：双图全闭兜底与 `close → done`）**：
   - 已补测试：`test_all_closed_drawings_fallback_to_last_validated_close_stage` 新增双图全闭序列（`validated(A)` → `validated(B)` → `B` 激活/受理/关闭 → `A` 激活/受理/关闭 ⇒ 兜底仍选最后注册的 `DRW-0002` 而非最后激活关闭的 `DRW-0001`，`select_stage == "close"`），再追加 `milestone.closed(M9)` 断言推进到 `"done"`。
4. **R1-P2 #3（`C-05` 全量套件 8 fail + 2 error）**：
   - 遵守写集边界（不越界改 `tests/test_artifact_closure.py`、`tests/test_change_dependency_e2e.py`、`tests/test_layers.py`、`tests/test_plan_segments.py`）。
   - 已在同环境下通过 `git archive HEAD` 临时无损副本完成未打补丁 `HEAD`（`8e3f011`）与当前工作区的逐项对照，落盘 `dispatch/M9/QUEUE-PROJECTION/run/05b-c05-head-baseline-diff.out`：两边的 65 条用例均产生**完全一致的 8 fail + 2 error**（与本补丁无关、零回归）。
   - 修改代码后已重跑完整 `C-05`（3750 tests），落盘 `dispatch/M9/QUEUE-PROJECTION/run/05-c05-full-suite.out`（UTF-8），仍是这完全相同的 8 fail + 2 error（3737 pass, 3 skip）；我们在汇报中将如实把 `C-05` 标为因写集外 HEAD 预存故障而未全绿（绝不谎称全绿），交督导裁定豁免或另立修复单。

## 最终代码与行数核对

- 仅改动：`src/codist/next.py`、`tests/test_next_stage.py`（其余目录未动）。
- `src/codist/next.py`：压缩位置全部为注释与空行（4 处 `#` 注释 + 9 处顶层函数间双空行），UTF-8 行数 **641**（棘轮上限 641），PowerShell `Get-Content` 实测 **639**（≤ 641）。
- 最新全套复验落盘（全部在最终编辑后重跑）：
  - `01-c01-red.out`（先红 3 子用例）→ `01-c01-green.out`（15 tests OK, exit=0）
  - `02-c02-targeted.out`（7 模块 79 tests OK, exit=0）
  - `02b-supervisor.out`（`test_supervisor_queue` + `test_supervisor_wake` 39 tests OK, exit=0）
  - `03-c03-real-ledger.out`（`stage=dispatch`, `drawing.id=DRW-0027`, `pending_task=T01`, `has active_drawing key=False`）
  - `04-c04-gates.out`（13 门禁 `ALL GREEN`, exit=0）
  - `05-c05-full-suite.out`（3750 tests: 3737 pass, 3 skip, 8 fail + 2 error，全为写集外 HEAD 预存问题）
  - `05b-c05-head-baseline-diff.out`（`HEAD=8e3f011` 与当前工作区在 4 个失败模块上的 1:1 完全一致对照）
  - `06-c06-linecount.out`（`Get-Content Count: 639`, `UTF-8 splitlines: 641`）

请复审上述修改、边界条件与证据真实性，给出最终 `P0 / P1 / P2 / P3` 计数。
