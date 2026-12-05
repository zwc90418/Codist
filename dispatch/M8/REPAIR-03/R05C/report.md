STATUS: done

# R05-C 完工报告（T04a：`impact@2` 历史图纸 JSON 恢复 `scope`）

## 变更摘要

- `src/codist/impact_cone_inputs.py`：新增 `_scope_from_traces`，在 `_load_one` 的 `drawings/<id>.rev<N>.json` 回退分支里，若 `has_scope(d)` 为假，则从 `d["tasks"][i]["traces"]` 求确定性并集 `{"req_refs": sorted(reqs), "ac_refs": sorted(acs)}` 构造视图再过 `has_scope` 与既有核对（`drawing_id`/`revision`/`drawing_hash`/`jhash` 全部保留，未改 `impact_points.has_scope`）。任一 `tasks`/`traces`/`req_refs`/`ac_refs` 类型异常或并集为空均 fail-closed 返回 `(None, None)`，不拼部分 `scope`。
- `tests/test_impact_cone.py`：新增 `test_r05c_drawing_json_scope_recovery_and_negatives`（正例 + 7 组反例）与 `test_r05c_amend_repair_with_json_only_and_impact_v2_e2e`（`amend-cycle` 副本仅留 `DRW-9002.rev1.json` + 激活 `impact@2` 钉死 `DRW-9002.rev1` 后 `amend --reason repair --of 1` 退 0 并落 `drawing.validated`）。

## 自查清单

| 检查项 | 结论 |
|---|---|
| 定向测试与全量套件是否真实执行 | 是：`tests.test_impact_cone` → `Ran 15 tests in 5.612s` / `OK`；`tests.test_change_dependency_e2e` → `Ran 7 tests in 3.228s` / `OK`；全量 `unittest discover` → `Ran 3643 tests in 1311.002s` / `FAILED (failures=7, skipped=3)`（除工作区未提交 `reqdiscuss/codist/2026-11-24-m9-supervisor.md` 引起的 7 条既有红外全绿） |
| 是否放松任何既有断言 | 否（0 条既有断言被修改或删除；原 `test_p1_2_drawing_snapshot_without_scope_degrades` 原样通过） |
| 行数对照 | `src/codist/impact_cone_inputs.py`：改前 **198** 行 → 改后 **215** 行（净增 **+17** 行，≤25 上限，215/400） |
| 是否存在“为变绿而删测试/改夹具断言” | 否 |

## 全量套件既有 7 条失败（均与本改动无关）

1. `tests.test_claims_backfill.RepositoryClaimsTest.test_every_clause_has_a_claim_and_no_orphans`
2. `tests.test_claims_backfill.RepositoryClaimsTest.test_gate_is_clean`
3. `tests.test_claims_init_merge.MergeTest.test_real_claims_file_has_no_new_clause`
4. `tests.test_contract_e2e.EightEntrypointsE2ETest.test_each_entrypoint_exits_expected` (`entrypoint='EP-05'`)
5. `tests.test_contract_e2e.EightEntrypointsE2ETest.test_first_line_matches_entrypoint`
6. `tests.test_contract_e2e.RealRepoE2ETest.test_sources_check_is_green`
7. `tests.test_m5_integration.SevenEntrypointsTest.test_ep06_claims_init_write_in_temp_copy`

详单见 `dispatch/M8/REPAIR-03/R05C/receipt.md`。未做 Git 提交。
