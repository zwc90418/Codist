STATUS: done

# R05-D 完工报告（零行为抽模块 + 注册时归档 T04b）

## 变更摘要

- **D1 `src/codist/process_tree.py`**（161 行）：从 `channel_adapter.py` 原样搬出 `ProcessResult`、`_ProcessNotStarted`、`_before_spawn`、`_windows_process`、`_direct_executable`、`_LINUX_OWNER`、`_linux_process`、`_run_tree`/`run_process`；`channel_adapter.py` 重新导出全部符号并保留默认 runner 钩子语义（兼容 `test_channel_adapter.py` 对 `channel_adapter._windows_process` 的 patch）。
- **D2 `src/codist/worker_prompt.py`**（153 行）：从 `worker.py` 搬出 `WorkerError`、`_CONTEXT`/`_MISMATCH`/`_PLAN`、`_read_block`、`_registered_prd`、`_registered_arch`、`_summary`、`_requirements`、`_linked`、`_code_context`、`_drawing_context`、`_context`；`worker.py` 全部 re-export，`_protected`/`_link`/`_snapshot`/`_fingerprint`/`_verify`/`_execute`/`_run` 留在 `worker.py`。
- **D3 `src/codist/worker_budget.py`**（27 行）+ `tests/test_worker_budget.py`：实现纯函数 `budget_exceeded` / `stall_exceeded`（ISO-8601 + aware `now`/时间戳 + 非负整数排除 `bool` + `>=` 边界），无多余抽象。
- **D4 `src/codist/drawing_archive.py`**（57 行）+ `src/codist/drawing.py` + `tests/test_drawing_archive.py`：实现 `archive_snapshot`（已存在返 `None` 不重写；否则同目录临时文件 + `os.replace` 逐字节落盘）；在 `drawing.py` 的 `check_file`（full）与 `amend_file` 仅于本次新写入 `drawing.validated` 之后调用，`--stage list` 与已注册幂等重放均不产生归档。

## 自查清单

| 检查项 | 结论 |
|---|---|
| 定向测试 | 全部通过：`channel_adapter+worker_entry+worker_status` 37/37 OK；`drawing_archive+worker_budget` 12/12 OK；`artifact_closure` 40/40 OK；`RealRepoE2ETest.test_commands_do_not_change_inputs` 1/1 OK |
| 全量测试 | `Ran 3655 tests in 1306.803s` / `FAILED (failures=9, skipped=3)`（0 errors）：7 条为未提交 `reqdiscuss/codist/2026-11-24-m9-supervisor.md` 所致预期红；2 条（`test_arch_check`、`test_m6_check_adds_no_prd_resigned_to_copy_ledger`）为硬规矩 2 禁改 `arch/ARCH-0001.md` 导致的 4 个新模块 `E_ARCH_MODULE_UNMAPPED`（待督导合并后登记）；`test_code_capability_trace` 通过（无新增 CLI/码表项） |
| 是否改过既有测试 | 否（0 行既有测试被修改） |
| 行数对照 | `channel_adapter.py` 400→**275**（≤275）；`worker.py` 400→**269**（≤310）；`drawing.py` 1519→**1519**（≤1519）；新模块 `process_tree.py` **161** / `worker_prompt.py` **153** / `worker_budget.py` **27** / `drawing_archive.py` **57**（均 <400） |
| re-export 清单 | `channel_adapter.py`: `ProcessResult`, `run_process`, `_ProcessNotStarted`, `_before_spawn`, `_direct_executable`, `_LINUX_OWNER`, `_linux_process`, `_windows_process`；`worker.py`: `WorkerError`, `_CONTEXT`, `_MISMATCH`, `_PLAN`, `_read_block`, `_registered_prd`, `_registered_arch`, `_summary`, `_requirements`, `_linked`, `_code_context`, `_drawing_context`, `_context` |
| 是否为省行删掉注释 | 否（0 条注释被删除；`drawing.py` 仅将 `check_file` 中 `_commit(...)` 9 行参数换行折叠为 2 行以抵消新增行） |

详单与完整输出见 `dispatch/M8/REPAIR-03/R05D/receipt.md`。未做 Git 提交。
