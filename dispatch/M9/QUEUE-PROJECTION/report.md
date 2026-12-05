STATUS: partial

CHANGED:
- `src/codist/next.py`（UTF-8 `splitlines` = **641 行**，PowerShell `(Get-Content src/codist/next.py).Count` = **639 行**；`arch/ratchet.json` 上限 641 行，净增 0 行）：
  - `src/codist/next.py:60-89`：按裁定 R1 重写 `_latest_drawing_for(events, milestone)`，统一复用 `ledger_core.allowed_roles` 过滤事件角色，维护 `validated`（按图 ID 存最后一条 `drawing.validated` payload）、`registered`（已登记 `(id, rev)` 集合，仅放行已注册修订的 `drawing.activated`）、`last_seq`（`drawing.validated` 与有效 `drawing.activated` 最晚序号，平局按输入顺序）、`closed`（`drawing.closed` 加入、`drawing.reopened` 移除）；未闭候选集按 `last_seq` 最大返回 `validated` payload；候选集为空时兜底返回 `milestone` 命中的最后一条 `drawing.validated`；`milestone is None` 不做 milestone 过滤；不新增 `facts["active_drawing"]`。
  - 注释与空行压缩清单（共压出 15 行以持平 641 行上限，**未删任何校验语句或 docstring**）：
    1. 删除 `_events` 内 2 行 `#` 注释（原 L42–43）；
    2. 删除 `collect_facts` 内 2 行 `#` 注释（原 L372、L392）；
    3. 删除 CLI 分节 1 行 `#` 注释及其后 1 行空行（原 L583–584）；
    4. 将 9 处顶层函数间双空行压为单空行（`_events`/`_payload`/`_latest`/`_latest_drawing_for`/`_read_drawing`、`_task_states`/`_milestone_closed`/`_review_fact`/`_impact_record_exists`/`_drawing_pin_ok`/`_plan_milestones` 之间）。
- `tests/test_next_stage.py`（+191/-0 行，既有断言一字未改）：
  - 新增 `_build_projection_root` / `_projection_events` 夹具、`test_closed_drawing_excluded_and_latest_event_unclosed_selected`（8 个 subTest：R1 序列、M9b 闭图晚注册、未闭激活胜晚注册未闭、无激活排除闭图、`reopened` 重入候选、未注册修订激活被忽略、越权激活/闭图被忽略、越权重开被忽略）与 `test_all_closed_drawings_fallback_to_last_validated_close_stage`（单图全闭兜底 `close`、双图全闭区分最后 `validated` 与最后 `activated/closed` 仍选 `DRW-0002`、`milestone.closed` 后由 `close` 进 `done`）。
- 未碰禁区：`src/codist/next_model.py`、`tests/test_worker_entry.py`、`tests/test_ledger_query.py`、`src/codist/supervisor*.py`、`drawings/**`、`ledger/**`、`prd/**`、`arch/**`、`docs/**`、`run/**` 均未改动；**未执行任何 Git 写操作**（无 commit/reset/checkout/clean）。

EVIDENCE:
- `C-01`（先红后绿，`py -X utf8 -m unittest tests.test_next_stage -v`）：
  - **先红**（`dispatch/M9/QUEUE-PROJECTION/run/01-c01-red.out`，`exit=1`）：
    ```text
    FAIL: test_closed_drawing_excluded_and_latest_event_unclosed_selected (case='m9b_closed_a_validated_later_than_b_then_b_activated')
    AssertionError: 'DRW-0001' != 'DRW-0002'
    FAIL: test_closed_drawing_excluded_and_latest_event_unclosed_selected (case='unclosed_activated_beats_later_validated_unclosed')
    AssertionError: 'DRW-0003' != 'DRW-0002'
    FAIL: test_closed_drawing_excluded_and_latest_event_unclosed_selected (case='closed_a_never_selected_while_unclosed_b_exists')
    AssertionError: 'DRW-0001' != 'DRW-0002'
    Ran 15 tests in 0.209s
    FAILED (failures=3)
    ```
  - **后绿**（`dispatch/M9/QUEUE-PROJECTION/run/01-c01-green.out`，`exit=0`）：
    ```text
    Ran 15 tests in 0.202s
    OK
    ```
- `C-02`（`dispatch/M9/QUEUE-PROJECTION/run/02-c02-targeted.out`，`exit=0`）：7 模块（`test_next` / `test_next_stage` / `test_next_preflight` / `test_next_model_preflight` / `test_next_model_preflight_readonly` / `test_worker_entry` / `test_ledger_query`）**Ran 79 tests, OK**（既有断言零修改）。补充督导回归（`02b-supervisor.out`，`exit=0`）：`test_supervisor_queue` + `test_supervisor_wake` **Ran 39 tests, OK**。
- `C-03`（`dispatch/M9/QUEUE-PROJECTION/run/03-c03-real-ledger.out`，`exit=0`，真实账本 head_seq=474）：
  ```text
  stage: dispatch
  has active_drawing key: False
  drawing.id: DRW-0027
  drawing.revision: 1
  pending_task: T01
  task_states: {}
  ```
- `C-04`（`dispatch/M9/QUEUE-PROJECTION/run/04-c04-gates.out`，`exit=0`）：`py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite` 13 条门禁全 `exit=0`，末行 `ALL GREEN`（含 `05-arch exit=0`、`11b-ledger exit=0`）。
- `C-05`（`dispatch/M9/QUEUE-PROJECTION/run/05-c05-full-suite.out`，`exit=1` — **未通过，归因写集外 HEAD 预存故障**）：
  - 原生口径：`Ran 3750 tests in 1566.720s` / `FAILED (failures=8, errors=2, skipped=3)`。
  - 同环境无损 `HEAD`（`8e3f011`、`git archive` 临时目录）对照证据（`dispatch/M9/QUEUE-PROJECTION/run/05b-c05-head-baseline-diff.out`）：这 4 个写集外模块（`tests.test_artifact_closure`、`tests.test_change_dependency_e2e`、`tests.test_layers`、`tests.test_plan_segments`，共 65 tests）在未打补丁的 `HEAD 8e3f011` 与当前工作区产出**逐项完全一致的 8 failures + 2 errors**（6 项 `E_DRY_RUN_OPEN` 来自 `f016902` 干跑时序门、2 项 `U+FEFF` BOM + 1 项 `test_ledger_query` 导入 `codist.ledger`、1 项 `test_ledger_query` `current.jsonl` 注释）。本单遵守写集边界未越界修改，不谎称 C-05 全绿。
- `C-06`（`dispatch/M9/QUEUE-PROJECTION/run/06-c06-linecount.out`）：
  - `(Get-Content src/codist/next.py).Count` = **639**（≤ 641）
  - `(Get-Content -Encoding UTF8 src/codist/next.py).Count` = **641**（≤ 641）
  - Python UTF-8 `splitlines()` = **641**（等于 `arch/ratchet.json` 上限 641，与 `05-arch` 门禁口径一致）

RULING:
- 裁定 R1 语义 1–5（`validated` / `last_seq` / `closed`+`reopened` / `allowed_roles` / 注册 `(id, rev)` 校验 / 全闭兜底 / `milestone is None` / 无 `active_drawing` 键）：**已全部达成**。
- `C-01`（先红后绿 + 闭图排除 & 全闭兜底）：**PASS**（`exit=0`）。
- `C-02`（7 模块 79 条，既有断言零修改）：**PASS**（`exit=0`）。
- `C-03`（真实账本 `dispatch / DRW-0027 / T01`）：**PASS**（`exit=0`）。
- `C-04`（13 门禁 `ALL GREEN`）：**PASS**（`exit=0`）。
- `C-05`（全量套件全绿）：**FAIL（写集外 HEAD 预存 8 fail + 2 error，零回归已由 `05b-c05-head-baseline-diff.out` 证明；本单不自裁豁免）**。
- `C-06`（`next.py` 行数 ≤ 641）：**PASS**（`Get-Content` 639 / UTF-8 641）。

REVIEW:
- 轮次 1：`dispatch/M9/QUEUE-PROJECTION/review-r1.md`（`gpt-6.2-astra` 只读）— `P0: 0, P1: 0, P2: 3, P3: 1`（指出未注册修订激活、事件角色过滤、C-05 缺 HEAD 对照、双图全闭兜底测试）。
- 轮次 2：`dispatch/M9/QUEUE-PROJECTION/review-r2.md`（`gpt-6.2-astra` 只读）— **本单代码与测试 `P0: 0, P1: 0, P2: 0, P3: 0`**；含复审材料总计 `P0: 0, P1: 0, P2: 0, P3: 1`（唯一 P3 为 `review-task-r2.md` 推算 pass 数口径，本报告已改为直接引用 unittest 原生口径 `Ran 3750 tests; failures=8, errors=2, skipped=3`）。

NEXT:
- 本单代码、测试与二轮只读复审已全部清零（代码/测试 `P0/P1/P2/P3 = 0`），`C-01/C-02/C-03/C-04/C-06` 全绿。
- 唯一未绿项为 `C-05` 中 4 个写集外测试文件的 10 条 `HEAD 8e3f011` 预存失败/错误（`05b-c05-head-baseline-diff.out` 已证实与本补丁无关、零回归）。请督导裁定：按基线零回归豁免 `C-05` 预存红项以验收本单，或先由独立修复单恢复该 4 份写集外测试后再复跑 `C-05`。
