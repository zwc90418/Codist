# R05-C 验收收据（T04a）

- 工作区：`F:\codist`
- 修改文件（严格落在写集内）：
  - `src/codist/impact_cone_inputs.py`（198 行 → 215 行，净增 +17 行）
  - `tests/test_impact_cone.py`（+152 行，仅新增 2 个测试方法，未改任何既有断言）
  - `dispatch/M8/REPAIR-03/R05C/{report.md,receipt.md}`

## 1. 定向测试 `tests.test_impact_cone`

```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m unittest tests.test_impact_cone -q
```

- 退出码：`0`
- 关键输出：
  ```text
  ----------------------------------------------------------------------
  Ran 15 tests in 5.612s

  OK
  ```

## 2. 定向测试 `tests.test_change_dependency_e2e`

```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m unittest tests.test_change_dependency_e2e -q
```

- 退出码：`0`
- 关键输出：
  ```text
  ----------------------------------------------------------------------
  Ran 7 tests in 3.228s

  OK
  ```

## 3. 全量测试套件 `unittest discover`

```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m unittest discover -s tests -t . -q
```

- 退出码：`1`（仅由工作区未提交的 `reqdiscuss/codist/2026-11-24-m9-supervisor.md` 触发 `E_SRC_NO_DISPOSITION` 导致 7 条既有红；除该 7 条既有红外全绿）
- 关键输出：
  ```text
  ----------------------------------------------------------------------
  Ran 3643 tests in 1311.002s

  FAILED (failures=7, skipped=3)
  ```
- 7 条既有失败清单：
  1. `FAIL: test_every_clause_has_a_claim_and_no_orphans (tests.test_claims_backfill.RepositoryClaimsTest.test_every_clause_has_a_claim_and_no_orphans)`
  2. `FAIL: test_gate_is_clean (tests.test_claims_backfill.RepositoryClaimsTest.test_gate_is_clean)`
  3. `FAIL: test_real_claims_file_has_no_new_clause (tests.test_claims_init_merge.MergeTest.test_real_claims_file_has_no_new_clause)`
  4. `FAIL: test_each_entrypoint_exits_expected (tests.test_contract_e2e.EightEntrypointsE2ETest.test_each_entrypoint_exits_expected) (entrypoint='EP-05')`
  5. `FAIL: test_first_line_matches_entrypoint (tests.test_contract_e2e.EightEntrypointsE2ETest.test_first_line_matches_entrypoint)`
  6. `FAIL: test_sources_check_is_green (tests.test_contract_e2e.RealRepoE2ETest.test_sources_check_is_green)`
  7. `FAIL: test_ep06_claims_init_write_in_temp_copy (tests.test_m5_integration.SevenEntrypointsTest.test_ep06_claims_init_write_in_temp_copy)`

## 4. 行数与变更范围核对

```powershell
(Get-Content F:\codist\src\codist\impact_cone_inputs.py).Count
git diff --stat -- src/codist/impact_cone_inputs.py tests/test_impact_cone.py
```

- `src/codist/impact_cone_inputs.py`：`215` 行（改前 `198` 行，净增 `+17` 行 ≤ 25，上限 400）
- `git diff --stat`（本任务改动）：
  ```text
  src/codist/impact_cone_inputs.py |  22 +++++-
  tests/test_impact_cone.py        | 152 +++++++++++++++++++++++++++++++++++++++
  ```
  （`dispatch/M8/OPS-LOG.md` 为开工前工作区既有修改，本任务未触碰。）
