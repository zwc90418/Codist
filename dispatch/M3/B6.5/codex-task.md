# B6.5 codex 只读复核：派工事件 → 冻结门的契约

你是独立评审者。仓库 `F:\codist`，`$env:PYTHONPATH='F:\codist\src'`。**只读**：
不要改文件、不写账本、不写 Git、不跑会改仓库工作树的命令（不跑 `drawing amend/check` 指向真实
`drawings/**`，不跑 `failure`/`close`/`reopen`，不跑 `python -m unittest discover -s tests`）。
允许跑只读命令，以及只写临时目录的测试：

```
py -m unittest tests.test_task_freeze
py -m unittest tests.test_drawing_amend tests.test_dispatch_events tests.test_change_dependency_e2e
py dispatch/M3/B6.5/red-proof.py   # 红证：把冻结门换回修复前实现，接缝测试必须失败
```

## 背景

codex B6 的 P1-1（`dispatch/M3/B6/codex.md`）：`drawing.py` 的冻结门读
`payload.task_id`，而 B3 的真实派工事件是 `dispatch.requested` / `dispatch.ended`，
payload 里的任务号字段是 `target`，`object.kind == "dispatch"`。结果真实 producer 写的事件
进冻结门后冻结集合为空，改已派工任务的 `expected` 不报 `E_REVISION_DROPS_ACCEPTED`。

本轮只修这个契约，改动面：

- `src/codist/drawing.py`：`DISPATCH_EVENTS` / `FROZEN_EVENTS`；新增
  `_dispatch_targets()`（`dispatch_id → target` 配对表）与 `_frozen_task_id()`（任务号字段的
  **唯一**解析点）；`_frozen_tasks()` 改为调用它。`dispatch.py` 的事件字段未改。
- `tests/test_task_freeze.py`：新增 `DispatchFreezeContractTest`（4）与
  `DispatchProducerSeamTest`（6）。
- 工作树里另有督导对 `dispatch/M1/manual.jsonl` 的 AC-61 验收改动（B6 P1-2，不是本任务）；
  本轮只把两处硬编码的 `pending_manual` 期望从 `["AC-02","AC-61"]` 同步为 `["AC-02"]`
  （`tests/test_manual_milestone.py:95`、`tests/test_contract_checklist.py:331`），
  `manual.jsonl` 与 AC-61 证据未改。**不要把它算成本任务的实现 P0/P1**；如需提，放 P2。

## 判据（只判这三条，逐条给结论）

1. **真实 producer 事件能否触发冻结**：用 B3 的真实 producer
   （`dispatch.parse_spec` + `dispatch.request`/`dispatch.end`，见 `tests/test_task_freeze.py`
   的 `record_dispatch`）写 `target=T01` 的事件，改已派工任务的 `expected`/`traces` 后
   `drawing.amend_file` / `drawing.check_file` 是否报 `E_REVISION_DROPS_ACCEPTED`。
   还要看：未派工任务是否仍可改；`dispatch.ended` 的 payload 没有 target，是否按
   `dispatch_id` 配对回查而不是把 `object.id`（dispatch_id）当任务号。
2. **旧口径是否兼容**：`payload.task_id`（`task.activated`/`task.completed`/
   `task.accepted`，以及历史上把任务号写进 dispatch payload 的夹具）是否仍冻结；
   `task.accepted` 的 `drawing_id` 归属过滤是否仍在。
3. **测试是否真会红**：接缝测试是否真的依赖新契约。跑
   `py dispatch/M3/B6.5/red-proof.py`：它把 `drawing._frozen_tasks` monkeypatch 回修复前
   实现，必须**恰好** `testsRun=6 failures=6 errors=0`；再跑
   `py -m unittest tests.test_task_freeze` 必须 26 个全过。检查测试不是只在
   旧口径下通过（比如自己手搓 `task_id` 事件而不是用 producer），也检查 ended 配对
   分支有没有被 requested 的冻结结果掩盖（`DispatchFreezeContractTest` 有直接打
   `_dispatch_targets` / `_frozen_task_id` 的断言）。

## 输出

第一行 `P0=n / P1=n / P2=n`；逐条 `[P0/P1/P2] 文件:行 问题 → 建议`；
最后写“未发现未处置 P0/P1”或列出阻断。不要泛泛评论，不要重复背景。
