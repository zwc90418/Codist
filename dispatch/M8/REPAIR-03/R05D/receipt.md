# R05-D 验收收据（零行为抽模块 + 注册时归档 T04b）

- 工作区：`F:\codist`
- 改动范围（严格落在写集内，未触碰任何禁写路径，未做 Git 提交）：
  - 新增源码：`src/codist/process_tree.py`、`src/codist/worker_prompt.py`、`src/codist/worker_budget.py`、`src/codist/drawing_archive.py`
  - 修改源码：`src/codist/channel_adapter.py`、`src/codist/worker.py`、`src/codist/drawing.py`
  - 新增测试：`tests/test_worker_budget.py`、`tests/test_drawing_archive.py`（既有测试 0 修改）
  - 回执文件：`dispatch/M8/REPAIR-03/R05D/{report.md,receipt.md}`

## 1. 行数核对表

命令（逐文件执行）：
```powershell
py -X utf8 -c "import pathlib;print(len(pathlib.Path(p).read_text(encoding='utf-8').splitlines()))"
```

| 文件 | 改前 | 改后 | 目标 | 结论 |
|---|---:|---:|---|---|
| `src/codist/channel_adapter.py` | 400 | **275** | ≤275 | 通过 |
| `src/codist/worker.py` | 400 | **269** | ≤310 | 通过 |
| `src/codist/drawing.py` | 1519 | **1519** | ≤1519 | 通过 |
| `src/codist/process_tree.py` | —（新） | **161** | <400 | 通过 |
| `src/codist/worker_prompt.py` | —（新） | **153** | <400 | 通过 |
| `src/codist/worker_budget.py` | —（新） | **27** | <400 | 通过 |
| `src/codist/drawing_archive.py` | —（新） | **57** | <400 | 通过 |

## 2. 证据命令 1：`test_channel_adapter` + `test_worker_entry` + `test_worker_status`

```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m unittest tests.test_channel_adapter tests.test_worker_entry tests.test_worker_status -q
```

- 退出码：`0`
- 关键输出：
  ```text
  ----------------------------------------------------------------------
  Ran 37 tests in 19.117s

  OK
  ```

## 3. 证据命令 2：`test_drawing_archive` + `test_worker_budget`

```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m unittest tests.test_drawing_archive tests.test_worker_budget -q
```

- 退出码：`0`
- 关键输出：
  ```text
  ----------------------------------------------------------------------
  Ran 12 tests in 0.378s

  OK
  ```

## 4. 证据命令 3：`test_artifact_closure`

```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m unittest tests.test_artifact_closure -q
```

- 退出码：`0`
- 关键输出：
  ```text
  ----------------------------------------------------------------------
  Ran 40 tests in 0.570s

  OK
  ```

## 5. 补充定向验证：`RealRepoE2ETest.test_commands_do_not_change_inputs`

```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m unittest tests.test_contract_e2e.RealRepoE2ETest.test_commands_do_not_change_inputs -q
```

- 退出码：`0`
- 关键输出：
  ```text
  ----------------------------------------------------------------------
  Ran 1 test in 2.176s

  OK
  ```

## 6. 证据命令 4：全量测试套件 `unittest discover`

```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m unittest discover -s tests -t . -q
```

- 退出码：`1`
- 关键输出：
  ```text
  ----------------------------------------------------------------------
  Ran 3655 tests in 1306.803s

  FAILED (failures=9, skipped=3)
  ```
- 9 条失败逐条说明（0 errors，其余 3646 条全绿；`tests.test_code_capability_trace` 通过）：
  - **组 A（7 条，预期红：工作区未提交 `reqdiscuss/codist/2026-11-24-m9-supervisor.md` 锚点未判定）**：
    1. `tests.test_claims_backfill.RepositoryClaimsTest.test_every_clause_has_a_claim_and_no_orphans`
    2. `tests.test_claims_backfill.RepositoryClaimsTest.test_gate_is_clean`
    3. `tests.test_claims_init_merge.MergeTest.test_real_claims_file_has_no_new_clause`
    4. `tests.test_contract_e2e.EightEntrypointsE2ETest.test_each_entrypoint_exits_expected (entrypoint='EP-05')`
    5. `tests.test_contract_e2e.EightEntrypointsE2ETest.test_first_line_matches_entrypoint`
    6. `tests.test_contract_e2e.RealRepoE2ETest.test_sources_check_is_green`
    7. `tests.test_m5_integration.SevenEntrypointsTest.test_ep06_claims_init_write_in_temp_copy`
  - **组 B（2 条，硬规矩 2 禁改 `arch/ARCH-0001.md` 所致，待督导合并后登记 4 个新模块）**：
    8. `tests.test_m5_gates.GatesTest.test_arch_check`（`E_ARCH_MODULE_UNMAPPED` / `E_ARCH_LAYER_IMPORT_INPUT`：`drawing_archive.py`、`process_tree.py`、`worker_budget.py`、`worker_prompt.py`）
    9. `tests.test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger`（同上 4 个文件 `E_ARCH_MODULE_UNMAPPED`）

## 7. `git diff --stat` 与写集核对

```powershell
git diff --stat -- src/ tests/
git status --short -- src/ tests/ arch/ docs/ prd/ ledger/ drawings/ dispatch/M8/OPS-LOG.md
```

- 退出码：`0`
- 输出：
  ```text
   src/codist/channel_adapter.py | 151 ++++--------------------------------------
   src/codist/drawing.py         |  30 ++++-----
   src/codist/worker.py          | 145 ++--------------------------------------
   3 files changed, 35 insertions(+), 291 deletions(-)
   M src/codist/channel_adapter.py
   M src/codist/drawing.py
   M src/codist/worker.py
  ?? src/codist/drawing_archive.py
  ?? src/codist/process_tree.py
  ?? src/codist/worker_budget.py
  ?? src/codist/worker_prompt.py
  ?? tests/test_drawing_archive.py
  ?? tests/test_worker_budget.py
  ```
