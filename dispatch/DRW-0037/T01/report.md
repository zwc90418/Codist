STATUS: READY_TO_ACCEPT

# DRW-0037/T01 施工报告（Dispatch `D-5fcef9ab36a649138a198bbd80a5dc15` / Run `f2a80bfffd164ef9a2fcf26adff95341`）

## 1. 结论摘要

- **收尾状态**：**`READY_TO_ACCEPT`**（无阻断）。
- **核心改动**：
  - `src/codist/next.py`（实测 **`630` 行**，满足 `≤ 630` 与硬上限 `≤ 641`）：新增 `_role_allowed` 与 `_event_owner` 角色及坐标校验，提取 `_task_events` 统一过滤任务生命周期事件；`_task_states` 按 `ledger_core.allowed_roles` 过滤并保留非 skip/resume 合成事件兼容；新增 `_accepted_tasks` 全仓折叠已受理任务为排序后的 `DRW-xxxx/Txx`；`collect_facts` 新增只读事实 `accepted_tasks` 与 `skips`（经 `plan_model.fold_skips(verified)` 折叠，`SkipStateError` 转为 `NextError` 失败关闭）；删除重复的 `_SKILLS` 与 `_render`，改为复用 `next_model.skill_for` 与 `next_model.render_text`。
  - `src/codist/next_model.py`（实测 **`407` 行**，满足硬上限 `≤ 409`）：新增 `_dep_context` 合并本图已受理（bare + qualified）与 `facts["accepted_tasks"]` 及 `facts["skips"]`；`_dep_done` 改委托 `plan_model.resolve_dependency`、`plan_model.split_ref` 与 `plan_model.dependency_met`，阻断任何 `skipped`/未复活 `deferred`，并在 `superseded` 成环或缺 `superseded_by` 时失败关闭；`_pending_task` / `_ready_task` / `_missing_deps` 统一复用 `_dep_context`；`render_text` 在 `blocked_by` 渲染时补 `isinstance(item, str)` 过滤。
  - `src/codist/plan_model.py`：**未改动**（保持 **`547` 行**）。
  - `tests/test_next_cross_deps.py`（新建，**`351` 行**）：新增 5 条离线用例，覆盖跨图 `accepted` 放行与撤回/返修阻断、本图及跨图 `deferred` 阻断与复活受理、`superseded` 单/多跳及跨图改指与成环/缺改指/非法复活失败关闭、伪造 `worker` 角色受理/跳过忽略、旧合成 `facts` 兼容与 `render_text` 非字符串过滤。
- **门禁与架构检查全绿**：`C-01` 先红后绿（退出码 `1`，落盘早于 `src/` 修改）；`C-02`、`C-03`、`C-04` 全部退出 `0`；`codist.arch check` 退出 `0` 且 `findings=[]`。
- **本轮 baseline 评审零问题一次通过**：`reviews/D-5fcef9ab36a649138a198bbd80a5dc15.json`（`mode=baseline`，`round=1`），**P0 = `0`、P1 = `0`、开放 P2 = `0`**，三透镜 verdict 均为 `accepted`，结论 **`pass-with-notes`**。

---

## 2. 注册门禁证据、`codist.arch check` 与实测行数

### 2.1 红步骤与绿步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_next_cross_deps | 1 | run/01-C-01.out | 7046c5c7c2af0091dc479b152950fd93b342475b664f0b9e07924a14823c0f75 |
| C-02 | green | {python} -m unittest tests.test_next_cross_deps tests.test_next_stage tests.test_next_model_preflight tests.test_next_preflight | 0 | 02-C-02.out | a8b37df3df387a75ffc887f204724179be6c66b97249fb255c37442c2e8d1a8f |
| C-03 | green | {python} -m unittest tests.test_supervisor_wake tests.test_supervisor_queue | 0 | 03-C-03.out | 2f9f706296b4d9d06371a9b450be3150bca3525d609b88b31ee546e351016a40 |
| C-04 | green | {python} -m unittest tests.test_delegation_anchor | 0 | 04-C-04.out | d0753e03800f1f748a400e1eb562059fc346145c40e90079f5f11c6a20f3982a |

- **红证先红后绿说明**：`dispatch/DRW-0037/T01/run/01-C-01.out` 在修改任何 `src/` 文件前落盘（5 条新用例均在旧实现上以 `AssertionError` 失败，含 `CrossDependencyTest.test_cross_drawing_accepted_satisfies_dependency` 在 `next_model._ready_task` 抛 `AssertionError`），事后零修改；同字节副本同步保存于 `run/workers/f2a80bfffd164ef9a2fcf26adff95341/01-C-01.out`，并在 `run/workers/f2a80bfffd164ef9a2fcf26adff95341/gate-results.json` 按注册门禁逐条登记（`01-C-01.out`、`02-C-02.out`、`03-C-03.out`、`04-C-04.out`）。
- **绿证覆盖计数**：`C-02`（41 tests OK）、`C-03`（40 tests OK）、`C-04`（5 tests OK）；接线负例 `W-02`（`test_forged_worker_accepted_is_ignored`）与 `W-01`（`test_deferred_skip_does_not_satisfy_dependency`）单独复跑均退出 `0`。

### 2.2 架构检查、受审束与实测行数

- `codist.arch check arch/ARCH-0001.md --root . --json`：退出码 **`0`**，`findings = []`（证据：`run/workers/f2a80bfffd164ef9a2fcf26adff95341/05-arch-check.out`，SHA-256 `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2`）。
- 实测行数：
  - `src/codist/next.py`：**`630` 行**（目标 `≤ 630`，硬上限 `≤ 641`）
  - `src/codist/next_model.py`：**`407` 行**（硬上限 `≤ 409`）
  - `src/codist/plan_model.py`：**`547` 行**（未改动）
  - `tests/test_next_cross_deps.py`：**`351` 行**（新增）
- 受审束：`dispatch/DRW-0037/T01/code-bundle.json`（`2,612` 字节，SHA-256 `905b86736d03cba5addcbc7dac1dd1820985ff05555acc19f3eed5ad4a427d5a`）；`dispatch/DRW-0037/T01/task.diff`（`31,732` 字节，SHA-256 `d7b5ef6048544e890aa91370282cba8d1f1241d209472535572fdcedb17065a6`）。

---

## 3. 本轮评审记录摘要

- **评审记录路径**：`reviews/D-5fcef9ab36a649138a198bbd80a5dc15.json`
- **评审模式与轮次**：`mode = baseline`，`self_review_round = 1`，`at = 2026-11-28T03:11:15+08:00`
- **评审通道与独立性**：`codex / custom / gpt-6.2-astra`（`effort=high`，`read_only=declared`，`independence_declared=true`）
- **问题计数**：**P0 = `0`**、**P1 = `0`**、**开放 P2 = `0`**（`findings = []`）
- **透镜裁定**：`arch = accepted`、`biz = accepted`、`break = accepted`，`trace_coverage = verified`（覆盖 `REQ-173`、`REQ-174` 与 `AC-53`、`AC-56`）
- **评审结论**：**`pass-with-notes`**

---

## 4. 开放 P2 逐条清单（交督导落账）

无新增开放 P2（本轮 `findings = []`，P0 = `0`、P1 = `0`、开放 P2 = `0`）。

---

## 5. 收尾状态与纪律核验

- **收尾状态**：**`READY_TO_ACCEPT`**（无阻断）。
- **纪律核验**：写集严格限定为 `src/codist/next.py`、`src/codist/next_model.py` 与新增 `tests/test_next_cross_deps.py`；未改动 `supervisor_wake.py`、`supervisor_queue.py`、`plan_model.py`、`drawing_graph.py`、`supervisor.py` 或任何既有测试文件；未触碰 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/P2-DEBT.json` 或任何注册表/确认件；未执行任何 Git 写操作。
