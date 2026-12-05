# B6.5 报告：派工事件 → 冻结门的契约修复（codex B6 P1-1）

## 0 结论

- **契约已统一**：B3 真实 producer 写的 `dispatch.requested` / `dispatch.ended` 现在按
  `payload.target` 进入冻结集合；旧口径 `payload.task_id` 继续生效。
- **接缝已证明**：不手搓事件，用 `dispatch.parse_spec` + `dispatch.request` / `dispatch.end`
  在临时根写真实事件，再走 `drawing.amend_file` / `drawing.check_file`；已派工任务改
  `expected` / `traces` 报 `E_REVISION_DROPS_ACCEPTED`，未派工任务可改。
- **测试**：`tests.test_task_freeze` 15 → **26**；全量 **1808 tests OK**（基线 1797 + 新增 11）。
- **codex**：round 1 `P0=0 / P1=0 / P2=2`（都是测试红证质量），修完后 round 2
  **`P0=0 / P1=0 / P2=0`**。codex 的只读沙箱不能创建临时目录，测试由本会话实跑（见 §3）。

## 1 契约口径

任务号字段只在 `src/codist/drawing.py:1073` 的 `_frozen_task_id()` 一处解析；
`_dispatch_targets()`（`drawing.py:1052`）只建 `dispatch_id → target` 配对表；
`_frozen_tasks()`（`drawing.py:1114`）只做 drawing 归属过滤，不再碰任务号字段。

| 事件 | 任务号来源 | 说明 |
|---|---|---|
| `dispatch.requested`（真实） | `payload.target`，且 `object.kind == "dispatch"` | B3 producer；`object.id` 是 `dispatch_id` |
| `dispatch.ended`（真实） | payload 没有 `target`；按 `payload.dispatch_id` 查配对表 | 不把 `dispatch_id` 当任务号 |
| `task.activated/completed/accepted`（旧口径） | `payload.task_id`；缺字段退回 `object.kind == "task"` 的 `object.id` | 历史事件仍冻结 |
| 历史 dispatch 夹具（旧口径） | `payload.task_id` | 在 dispatch 分支解析不到 target 时继续走旧口径 |
| drawing 归属 | `payload.drawing_id`（有则必须等于本图） | 派工事件没有该字段 → 按任务号全局冻结（见 §5） |

`dispatch.py` 的事件字段、`drawing@6` 语义、已注册图纸均未改。

## 2 接缝测试（新增 11 条）

`tests/test_task_freeze.py`：

| 类 | 用例 | 判据 |
|---|---|---|
| `DispatchFreezeContractTest`（5） | `test_real_requested_target_freezes` | 真实 `target` → `T01` 进冻结集合 |
| | `test_ended_half_pairs_with_requested` | ended + requested 同 `dispatch_id`，集合仍是 `{"T01"}` |
| | `test_ended_pairing_is_exercised_without_requested_in_the_freeze_loop` | 直接打 `_dispatch_targets` / `_frozen_task_id`：有配对 → `T01`，无配对 → `None`（防止被 requested 结果掩盖） |
| | `test_ended_only_does_not_use_dispatch_id_as_task` | ended 单独出现不把 `D-1` 当任务号 |
| | `test_object_id_fallback_requires_task_kind` | 只有 `object.kind == "task"` 才能退回 `object.id` |
| `DispatchProducerSeamTest`（6） | `test_dispatched_expected_change_is_refused` | 真实 producer 写 `T01`，amend 改 `expected` → `E_REVISION_DROPS_ACCEPTED`，且事件/产物/REGISTRY 一字节不变 |
| | `test_dispatched_traces_change_is_refused_by_upgrade_check` | 同一事件对，普通升版改 `traces` → 冻结码，rev2 不落盘 |
| | `test_undispatched_task_in_same_drawing_stays_editable` | 同一张图：未派工 T01 可改（rev2 落盘）；已派工 T02 改 `expected` 被拒 |
| | `test_requested_half_without_ended_still_freezes` | 只有 requested 没有 ended，仍冻结 |
| | `test_unknown_dispatch_target_freezes_no_task` | `target=T99` 不在上一版任务表：不冻 T01、不崩、amend 放行 |
| | `test_legacy_task_id_payload_still_freezes` | dispatch 事件 payload 写 `task_id` 的旧口径仍冻结 |

**红证**：`dispatch/M3/B6.5/red-proof.py` 把 `drawing._frozen_tasks` 换回修复前实现，
只跑 6 条依赖新契约的测试，要求恰好 `testsRun=6 failures=6 errors=0`（实跑通过）；
当前实现下同一模块 26 tests OK。

## 3 验收命令与 exit code

| # | 命令 | exit | 结果 |
|---|---|---|---|
| 1 | `py -m unittest tests.test_task_freeze tests.test_drawing_amend tests.test_dispatch_events tests.test_change_dependency_e2e` | **0** | 88 tests OK |
| 2 | `py -m unittest discover -s tests` | **0** | **1808 tests OK** |
| 3 | `py -m codist.flow check --ladder` | **0** | `4 档、8 个 blocked 码、依赖门槛一致` |
| 4 | `py dispatch/M3/B6.5/red-proof.py` | **0** | `testsRun=6 failures=6 errors=0`（修复前实现下） |
| 5 | `py -m unittest tests.test_task_freeze` | **0** | 26 tests OK |

全量日志：`.tmp-b65-full2.log`（1797 基线 + 11 新增 = 1808）。

## 4 工作树外部漂移（说明，不计本任务缺陷）

开工时基线实测为 1797 tests / **2 failures**，与 `drawing` 契约无关：督导在本轮开始后
（15:00:59）把 `dispatch/M1/manual.jsonl` 的 AC-61 标为 verified 并加
`dispatch/M3/B6/AC-61.md`，而 `tests/test_manual_milestone.py:95` 与
`tests/test_contract_checklist.py:331` 仍硬编码 `pending_manual == ["AC-02","AC-61"]`。
本轮只把这两处期望同步为 `["AC-02"]`（`manual.jsonl`、AC-61 证据、B6 文档均未改），
全量才回到全绿；该外部改动不是本任务实现的一部分。

## 5 codex 与 P0/P1/P2

- round 1：`P0=0 / P1=0 / P2=2`
  - P2-1 ended 配对被 requested 冻结结果掩盖 → 新增直接打 `_dispatch_targets` /
    `_frozen_task_id` 的独立断言。
  - P2-2 红证脚本任意 failure/error 都返回成功 → 移到
    `dispatch/M3/B6.5/red-proof.py`，严格要求 `6/6/0`，环境错误也算失败。
- round 2：**`P0=0 / P1=0 / P2=0`**（`dispatch/M3/B6.5/codex.md`）。
  codex 的只读沙箱无法创建临时目录，测试实跑证据由本会话提供（§3）。

**已知边界（设计取舍，不计 codex P2）**：派工 payload 没有 `drawing_id`，`target` 只能是
任务号，因此同名任务（如多张图都有 `T01`）会被全局冻结——宁可多冻，不能让真实派工漏出
冻结集。要按图归属消歧必须给 `dispatch` 事件加字段，超出“不改 dispatch 事件字段”的边界，
记为后续债务。

## 6 边界

- 改：`src/codist/drawing.py`、`tests/test_task_freeze.py`、`tests/test_manual_milestone.py`、
  `tests/test_contract_checklist.py`、`dispatch/M3/B6.5/**`。
- 未改：`src/codist/dispatch.py`、`drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、
  真账本、Git；未注册任何图。
