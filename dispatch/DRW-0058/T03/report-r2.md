STATUS: done

# DRW-0058/T03 修复 R1 交付收据：关闭评审 4 P1 + 4 P2（REQ-202 / AC-228）

## 1. 逐条 P1 / P2 关闭映射

| 编号 | 修复改动与关键行号 | 对应断言 / 用例名 |
| --- | --- | --- |
| **P1-1** 前报绑定不得由提交方事后补填 | `cross_dispatch_prior.py`: `_write_persisted_binding` (L376-L415)、`_read_persisted_binding` (L417-L449)、`select_prior(..., persist=True)` (L480-L518)、`_verify_prior_with_events` (L521-L560)。派发准备期原子持久化 `dispatch-runs/<dispatch_id>.json`（`codist/cross-dispatch-prior@1`，锚定 `ledger_head_seq`/`ledger_head_hash` 且禁止为已进账或已有落盘报告的派发事后补写）；受理仅以持久化运行证据为事实来源并与工具重算的最近报告五字段摘要逐项比对，提交里的 `prior_review`/`cross_dispatch_prior`/`prior` 仅作断言对象。`dispatch.py`: `select_cross_dispatch_prior(..., persist=False)` (L762-L786)。 | `test_accept_latest_persisted_same_task_report`（原 C-06 事后补填改作拒绝 `E_REVIEW_RECORD_STALE`，另验事后 `persist=True` 被拒与派发真绑定后受理通过）、`test_accept_persisted_dispatch_binding_roundtrip`（真实 `dispatch.select_cross_dispatch_prior(persist=True)` + `submit.accept_code` 正例及断言冲突反例） |
| **P1-2** 公开入口不得接受调用方可注入历史 | `cross_dispatch_prior.py`: 公开 `select_prior` (L480-L518)、`verify_prior_continuity` (L563-L573)、`recheck_prior_at_commit` (L576-L597) 移除 `events=` 参数，强制经 `_load_verified_events` (L160-L164) 自读已验证账本；内部快照复用收私有为 `_verify_prior_with_events` (L521-L560)。`dispatch.py`: `select_cross_dispatch_prior` (L762-L786) 与 `submit.py`: `verify_cross_dispatch_prior` (L698-L709) 显式声明关键字参数，不再接受 `events=`。 | `test_public_entries_reject_injected_truncated_history`（四处公开入口传 `events=` 均抛 `TypeError`；磁盘存在 D1/D2 时公开入口自读账本拒绝指定 D1 并指出 D2） |
| **P1-3** 半截派发不得取得当前派发资格 | `cross_dispatch_prior.py`: `_DispatchHistory` (L50-L53) 与 `_verified_dispatches` (L167-L199) 分离 `eligible`（仅限 `requested` + `started` + `ended` 完整派发）与 `all_task_seqs`（当前派发序号，仅用于 superseded 检查不授予贡献前报资格）；`_scan_task_reports` (L264-L315) 仅扫描 `history.eligible`；`_verify_prior_with_events` (L529-L530) 要求 `dispatch_id in history.eligible`。 | `test_unverified_or_damaged_dispatch_history_never_used_as_prior`（覆盖仅有 `requested` 的 `D-half` 与 `requested+started` 无 `ended` 的 `D-started`：传作当前 `dispatch_id` 时 `select_cross_dispatch_prior` 返回 `None`、显式指定其报告与 `verify_cross_dispatch_prior` 均以 `E_FIELD_OUT_OF_RANGE` 拒绝） |
| **P1-4** 按适用契约启用、不误伤旧任务 | `cross_dispatch_prior.py`: `drawing_declares_req_202` (L95-L108) 与 `should_enforce_for_submission` (L110-L118)；`submit.py`: `accept_code` (L744-L760) 仅在任务图纸声明 `REQ-202`、存在 `dispatch-runs/<dispatch_id>.json` 运行证据、或提交显式携带前报断言字段时启用新核验；旧任务与无前报首轮按原语义受理。 | `test_contract_gated_applicability_with_supervisor_submission_shapes`（使用真实 `supervisor_wake.py:282,317` 与 `supervisor.py:227` 提交形状覆盖：① 旧任务无绑定照常 `accepted`；② REQ-202 缺绑定双形状均报 `E_REVIEW_RECORD_STALE`；③ 绑定与重算不一致拒；④ REQ-202 真绑定无自报字段双形状均 `accepted`） |
| **P2-1** 按文档 schema/类型/候选收据识别正式报告 | `cross_dispatch_prior.py`: `_read_markers` (L201-L221) 删除 `.review.json`/`.placeholder.json` 文件名后缀过滤，统一按 `schema == codist/review@2` 且 `type == "code"` 识别正式报告，并继续经 `_check_candidate_integrity` (L235-L261) 与 `candidate.json` 核验。 | `test_formal_report_with_review_json_suffix_selected_by_schema`（经真实 `codist.review run` 发布 `reviews/RV-d2.review.json`，与旧 `review-record@1`/`placeholder@1` 并存，正常选中绑定并通过 `submit.accept_code`） |
| **P2-2** 核验到受理落账边界竞态复核 | `cross_dispatch_prior.py`: `recheck_prior_at_commit` (L576-L597)；`submit.py`: `recheck_cross_dispatch_prior` (L712-L723) 与 `accept_code` (L769-L781) 在 `store.locked()` 受理提交边界携带核验所得 `verified_prior` 复读已验证账本、持久化绑定、最新轮次与前报字节摘要，并在结果中透出 `prior`（非空时）。 | `test_commit_boundary_recheck_detects_race_replacement_and_new_round`（覆盖核验后受理前：竞态 A 前报字节被替换、竞态 B 同派发落盘新轮次 round 2、竞态 C 新派发落盘，均以 `E_REVIEW_RECORD_STALE` 拒绝） |
| **P2-3** `DispatchError` 透传结构化 `.code` | `dispatch.py`: `_CodedDispatchError(DispatchError)` (L754-L759) 保留既有 `kind`/`detail` 与 `isinstance(..., dispatch.DispatchError)`，透传结构化 `code`；`select_cross_dispatch_prior` (L784-L786) 抛出该异常。 | `test_reject_explicit_older_report` (C-07)、`test_reject_skipped_intermediate_round` (C-08) 及全部边界测试均直接断言 `caught.exception.code`（不再在 `detail` 文案里搜错误码） |
| **P2-4** 五键齐全且 `prior.path=null` 显式报 `E_FIELD_OUT_OF_RANGE` | `cross_dispatch_prior.py`: `_validate_prior_summary` (L139-L158) 移除 `assert path is not None`，显式检查 `value["path"] is not None` 与归一化结果并抛出 `PriorError(INVALID, "/prior/path", ...)`；`_task_and_artifact` (L120-L129) 亦移除 `assert`。 | `test_null_prior_path_rejected_with_field_out_of_range_not_assertion_error`（覆盖 `dispatch.select_cross_dispatch_prior`、`submit.verify_cross_dispatch_prior`、公开 `submit.accept_code` 提交字段与 `dispatch-runs/<id>.json` 文件内 `path=null`，均报 `E_FIELD_OUT_OF_RANGE` 而非 `AssertionError`） |

## 2. 写集与行数统计

严格只改动指定写集，未触碰任何禁区路径（`review*.py`、`supervisor_*.py`、`closure*`、`gate_pairing*`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`prd/**`），未 commit，未自发评审。

按 `len(Path(p).read_text('utf-8').splitlines())` 实测：

| 文件 | 修复前 | 修复后实测 | 预算上限 | 最大函数行数 | 结论 |
| --- | ---: | ---: | ---: | ---: | --- |
| `src/codist/cross_dispatch_prior.py` | 388 | **597** | ≤600 | 52 (`_scan_task_reports`) | 达标 |
| `src/codist/dispatch.py` | 796 | **826** | ≤900 | 131 (`_execute`) | 达标 |
| `src/codist/submit.py` | 725 | **782** | ≤800 | 57 (`accept_code`) | 达标 |
| `tests/test_m10_cross_dispatch.py` | 407 | **845** | 不限 | 92 | 离线测试 |

## 3. 验证命令与退出码

| 命令 | 退出码 | 结果 |
| --- | ---: | --- |
| `python -X utf8 -m unittest -v tests.test_m10_cross_dispatch` | **0** | 14/14 OK（含 C-06/C-07/C-08 与全部 P1-1..P1-4、P2-1..P2-4 正反例） |
| `python -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_accept_latest_persisted_same_task_report tests.test_m10_cross_dispatch.CrossDispatch.test_reject_explicit_older_report tests.test_m10_cross_dispatch.CrossDispatch.test_reject_skipped_intermediate_round` | **0** | 3/3 OK（C-06 / C-07 / C-08 精确命名用例） |
| `python -X utf8 -m unittest tests.test_dispatch_events tests.test_submit_review_report` | **0** | 53/53 OK |
| `python -X utf8 -m unittest tests.test_code_bundle tests.test_m10_gate_consistency` | **0** | 10/10 OK |
| `python -X utf8 -m unittest tests.test_m10_cross_dispatch tests.test_dispatch_events tests.test_submit_review_report tests.test_code_bundle tests.test_m10_gate_consistency` | **0** | 77/77 OK（全套合跑） |
| `git diff --check -- src/codist/cross_dispatch_prior.py src/codist/dispatch.py src/codist/submit.py tests/test_m10_cross_dispatch.py` | **0** | 无空白/行尾问题 |
| `python -X utf8 -m codist.arch check arch/ARCH-0001.md` | **1** | 红项见下节；零越层/零环依赖/零函数超限 |

### `arch check` 红项如实抄录

- **既有 DRW-0058/T04 遗留（未归层，非本写集）**：
  - `E_ARCH_MODULE_UNMAPPED /modules: src/codist/closure_red_receipt.py 未映射为 existing`
  - `E_ARCH_MODULE_UNMAPPED /modules: src/codist/gate_pairing_core.py 未映射为 existing`
  - `E_ARCH_LAYER_IMPORT_INPUT` ×14（全部指向未归层的 `closure_red_receipt` 与 `gate_pairing_core`）
- **共享工作区并行 DRW-0056 WIP（非本写集）**：
  - `E_ARCH_RATCHET_GROWTH /ratchet/src/codist/review_checks.py: src/codist/review_checks.py 从 1817 增到 1999，无足额增长审批`
- **本任务写集行数增长（操作员已批 50% 棘轮，待督导以 ARCH 升版结算，本任务未动 ARCH / ledger）**：
  - `E_ARCH_RATCHET_GROWTH /ratchet/src/codist/dispatch.py: src/codist/dispatch.py 从 791 增到 826，无足额增长审批`
  - `E_ARCH_RATCHET_GROWTH /ratchet/src/codist/submit.py: src/codist/submit.py 从 712 增到 782，无足额增长审批`
  - `E_ARCH_RATCHET_GROWTH /ratchet/src/codist/cross_dispatch_prior.py: src/codist/cross_dispatch_prior.py 超过 400 行且不在基线`
- **施工期告警（非红项）**：`W_ARCH_PLANNED_MATERIALIZED`（`cross_dispatch_prior.py`、`gate_pairing.py`、`supervisor_bundle_state.py`）与 `W_ARCH_BUDGET_UNCALIBRATED`。
