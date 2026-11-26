STATUS: ready_to_accept

# DRW-0027 T02 施工报告：对齐既有禁写集、ADR 等价、impact@2 回退与注册归档证据（REQ-171 / AC-197 c1,c3,c4,c5）

## 1. 结论摘要

- **任务标识**：`DRW-0027/T02`（`task_kind: align`，`attempt: 0`），Dispatch ID `D-a82eb62ff7ee4429b981562690b51363`，Run ID `b3195f4306fc4c1e9ba9680b12c55140`。
- **零代码改动对齐完成**：`touches: []`，未修改 5 个既有实现模块（`src/codist/worker.py` 399 行、`src/codist/review_placeholder.py` 554 行、`src/codist/slice_digest.py` 362 行、`src/codist/impact_cone_inputs.py` 216 行、`src/codist/drawing_archive.py` 57 行）及 4 个既有测试模块（`tests/test_worker_entry.py` 629 行、`tests/test_adr_id_format.py` 89 行、`tests/test_impact_cone.py` 1508 行、`tests/test_drawing_archive.py` 153 行），未修改任何源码、既有测试或禁写目录/账本/注册表。
- **AC-197（c1/c3/c4/c5）全部 8 条注册门禁通过（`exit=0`）**：`C-01`–`C-08` 真实输出已落盘于 `run/workers/b3195f4306fc4c1e9ba9680b12c55140/gate-C-0{1..8}.out`，并按顺序登记在 `run/workers/b3195f4306fc4c1e9ba9680b12c55140/gate-results.json`（经 `worker_receipt.gate_receipts` 核验 8/8 匹配）。AC-197/c2 归 `T03`，不在本任务范围内。
- **同轮 `@2` 代码评审已发布并通过校验**：`reviews/D-a82eb62ff7ee4429b981562690b51363.json`（SHA-256 `c1c8498817bedae6e1d1ec0dae213a028dda4940e0b4fd9326a3103c5a3e88c1`，`dispatch_id=D-a82eb62ff7ee4429b981562690b51363`、`round=1`、`conclusion=pass-with-notes`、`coverage` 覆盖 4/4 面、`verdict={arch: accepted, biz: accepted, break: accepted}`、`independence_declared=true`、`P0=0, P1=0, P2=0, P3=2`），`codist.review check` 返回 `records=ok`。

## 2. 逐条注册门禁证据（AC-197 c1, c3, c4, c5）

| 编号 | 意图 | 命令 | 退出码 | 输出文件（相对本次 run 目录） | SHA-256 |
|---|---|---|---|---|---|
| C-01 | green | `{python} -m unittest tests.test_worker_entry.WorkerEntry.test_denylist_blocks_placeholder_and_dry_run_but_allows_review_report` | `0` | `gate-C-01.out` | `1c98265903932618168b76bef6851eceb6e2be79c4fc4be09412f916d7e317d6` |
| C-02 | green | `{python} -m unittest tests.test_worker_entry.WorkerEntry.test_protected_tree_internal_directory_link_is_blocked` | `0` | `gate-C-02.out` | `ec2ba17c75ff1f0e9d3e5a5dc895a3f70a9f01294d1a1e8599bba91f59142219` |
| C-03 | green | `{python} -m unittest tests.test_adr_id_format.AdrIdFormatTest.test_same_rev_arch_with_two_digit_adr_and_three_digit_pin_no_stale` | `0` | `gate-C-03.out` | `541ecda6e32f2379d1df43ebd85e63a60fec9a775896c20776d68d158303d15a` |
| C-04 | green | `{python} -m unittest tests.test_adr_id_format.AdrIdFormatTest.test_one_and_four_digit_adr_ids_fail_schema` | `0` | `gate-C-04.out` | `1a52ff93b2b7c8bc576900f70c9062f5baedb573cf55507ec33070c999cd9b12` |
| C-05 | green | `{python} -m unittest tests.test_impact_cone.ImpactCone.test_r05c_amend_repair_with_json_only_and_impact_v2_e2e` | `0` | `gate-C-05.out` | `0f792bfe5ceadf87bbe2ee75903960f1cca3bde61727b149f456e4d57501ccb8` |
| C-06 | green | `{python} -m unittest tests.test_impact_cone.ImpactCone.test_r05c_drawing_json_scope_recovery_and_negatives` | `0` | `gate-C-06.out` | `20b9b770b41186ee177a6eecf5855200d97517df6419ea1762dc74ec90caf783` |
| C-07 | green | `{python} -m unittest tests.test_drawing_archive.DrawingArchiveRegistrationTest.test_full_check_and_amend_archive_exact_source_bytes_without_overwrite` | `0` | `gate-C-07.out` | `c0132cacd9cc06ee7a4fddf3d8ef2a706b5e4c0fc0804147dbcc17cb01b16cf9` |
| C-08 | green | `{python} -m unittest tests.test_drawing_archive.DrawingArchiveRegistrationTest.test_stage_list_produces_no_archive_file tests.test_drawing_archive.DrawingArchiveUnitTest.test_rejects_invalid_arguments` | `0` | `gate-C-08.out` | `f7f1ed64cb2842a319630933a5bea74b51dcb732ec9d1daafd682b7c8a73c886` |

- 门禁清单文件：`run/workers/b3195f4306fc4c1e9ba9680b12c55140/gate-results.json`。
- 架构门禁：`py -3.12 -m codist.arch check --root . arch/ARCH-0001.md` → `exit=0`，输出 `run/workers/b3195f4306fc4c1e9ba9680b12c55140/arch-check.out`（SHA-256 `4100474c170deac022558f6e204885cbed92b0461715a2e948ea4eae128a95eb`，仅存量告警 `W_ARCH_BUDGET_UNCALIBRATED`）。

## 3. 代码评审束与同轮 `@2` 评审收据

- 差异摘要：`dispatch/DRW-0027/T02/task.diff`（SHA-256 `1f06916fee0391acb20224134a8663a8cc92c311706bfbdcf70d22145330ec9a`，空代码差异说明）。
- 代码评审束：`dispatch/DRW-0027/T02/code-bundle.json`（SHA-256 `8c87daac56f78bed259f08b3b36c012d8147c2fef5418667330ced59e1cf9be0`，`changed: []`、`declared: []`、`undeclared: []`）。
- 评审命令：
  ```
  py -3.12 -m codist.review run --root . --json --type code --task DRW-0027/T02 --report reviews/D-a82eb62ff7ee4429b981562690b51363.json --dispatch-id D-a82eb62ff7ee4429b981562690b51363 --self-review-round 1 --at 2026-11-26T16:29:45+08:00
  ```
- 正式 `@2` 报告：`reviews/D-a82eb62ff7ee4429b981562690b51363.json`（评审通道 `codex / gpt-6.2-astra / custom / high`，`trace_coverage: verified`，`coverage` 覆盖 `anchors`/`req_refs`/`ac_refs`/`tasks` 四面，三透镜均 `accepted`，独立性声明 `true`）。
- 存量 P3 备忘（非阻断，按 T02 禁改既有源码与测试合同原样留存）：
  - `T02-BIZ-01`（`tests/test_worker_entry.py:293`）：C-01 放行分支通过辅助函数直接写报告路径而非调用 `codist.review run` 命令；
  - `T02-BIZ-02`（`tests/test_impact_cone.py:1388`）：C-06 负例覆盖哈希不符与结构畸形，未单列结构合法但 `req_refs`/`ac_refs` 空并集用例。

## 4. 守界自查

- `git diff -- src/ tests/ arch/ drawings/ prd/ reqdiscuss/ docs/` 为空；5 个既有源码模块与 4 个既有测试模块均零改动。
- 未改动 `ledger/`、`prd/`、`arch/`、`drawings/`、`reqdiscuss/`、`dispatch/**/dry-run.md`、`reviews/**/*.placeholder.json` 及任何注册确认块。
- 本轮非阻塞，未写 `terminal.json`。
