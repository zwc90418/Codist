# DRW-0048/T03 · run6（单点收尾）：验链也要按真实封套 kind 校验

`astra-r3.md`：**P0=0 / P1=1**。四问里前三问判通过（重派复用 `guard_dispatch`、无版本 task.blocked 按 `@1`、写入端按真实 `obj["kind"]` 拒绝 `system`+第九码）。唯一一条：

> **[P1] `ledger_core.py:967`** — `verify_chain` 已取得真实封套，却调用 `validate_payload(..., for_write=False)` 不传 `object_kind`，于是按默认 `"task"` 校验。r2 写入端**曾经**能留下的 `system` 封套 + `@2/BLOCK_NO_ROUTE` 记录，只要哈希链完整，仍会被 `verified_events()` 当已验证事件交付；而档四在 `supervisor_converge:210` 又按真实 kind 排除它。
> 应在验链时传入 `obj["kind"]`，并用这条哈希完整的错封套记录断言读取端报 `E_SEGMENT_TAMPERED`，而不是静默交付。

## 只做这一件

- `src/codist/ledger_core.py` 的 `verify_chain`：把真实封套 `obj["kind"]` 传给 `validate_payload`；读链遇到「封套 kind 与码 scope 不一致」时必须报 `E_SEGMENT_TAMPERED`（这是**篡改/非法记录**，不是输入错误）。
- 补用例（`tests/test_m10_redispatch.py` 或既有 ledger 套件内新增，别新建文件）：构造一条**哈希链完整**的「`system` 封套 + `@2/BLOCK_NO_ROUTE`」记录 → `verified_events()` 拒绝并报 `E_SEGMENT_TAMPERED`；同时断言「`task` 封套 + 第九码」的合法记录仍被正常交付（别矫枉过正）。
- 不许放宽既有 `E_SEGMENT_TAMPERED` 断言，不许因此改动 `for_write=True` 的写入语义。

## 完成判据

```bat
<py> -X utf8 -m unittest tests.test_m10_redispatch -v
<py> -X utf8 -m unittest tests.test_ledger_core -v
<py> -X utf8 -m unittest tests.test_event_payload_shapes -v
<py> -X utf8 -m unittest tests.test_worker_entry -v
<py> -X utf8 -m unittest tests.test_m10_preflight -v
<py> -X utf8 -m unittest tests.test_supervisor_converge -v
<py> -X utf8 -m unittest tests.test_worker_contract -v
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/flow_model.py src/codist/supervisor_judge.py src/codist/worker.py src/codist/ledger_shapes.py src/codist/supervisor_converge.py src/codist/ledger_core.py src/codist/ledger_store.py tests/test_m10_redispatch.py dispatch/M9/redispatch-list.json
```

只写九条声明路径（+ `draft.md`/`run/`）；不 Git；更新 `draft.md`（`STATUS: draft`），不写 `report.md`；写完即 idle。
