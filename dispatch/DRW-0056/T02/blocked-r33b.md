# DRW-0056/T02 R33b · 阻塞报告（rev4 预算裁定后仍未收口）

- 图纸：`DRW-0056` rev4（`drawing_hash=309720e6…`）。
- 结论：**仍被合同卡住，转 blocked。** 预算裁定本身可执行，但需要搬运约 600 行；
  当前会话在完成搬运前已无余量，且 13 项行为红灯未修完。代码停在
  「结构主体已落、预算未落、行为 13 红」的状态，**不可提交验收**。
- `blocked-r33.md` 保留为 R33 第一轮过程记录；本文件是 rev4 裁定后的第二轮记录。

## 1. 实测行数（`splitlines()`，与裁定表对齐）

| 文件 | rev4 上限 | 实测 | 差 |
|---|---:|---:|---:|
| `doc_facts.py` | 400 | **389** | +11 余量 |
| `doc_snapshot.py` | 400 | **642** | **超 242** |
| `doc_delta.py` | 400 | **378**（含压缩索引器 112 行） | 余 22 |
| `doc_materials.py`（新） | 400 | **0（未创建）** | 需从 0 写约 400 |
| `doc_review.py` | 400 | **367** | 余 33 |
| `review_checks.py` | 1817 | **1672** | 余 145 |
| `review_store.py` | 1202 | **1148** | 余 54 |
| `review_model.py` | 616 | **613** | 余 3 |
| `milestones.py` | 948 | **874** | 余 74 |

## 2. 预算裁定可执行的精确切法（已按函数实测，供下一轮直接照做）

### 2.1 `doc_delta` → 339 行（0 分号）

- 移出索引器：`_json_ws` 3 + `_json_obj_pairs` 10 + `_json_arr_elems` 8 +
  `_has_dup_json_keys` 5 + `_slice_spans` 70 + `_text_info` 16 = **112 行（压缩式）**，
  展开后约 **274 行** 搬去 `doc_materials`。
- 移入分片纯工具：`shard_text` 40 + `assign_pending_buckets` 9 + `shard_line_maps` 24 =
  **73 行**（从 `doc_snapshot` 搬入，纯内存、无 Path）。
- 净结果：378 − 112 + 73 = **339**，且全模块 0 分号。

### 2.2 `doc_materials` ≈ 403 → 需再压 3–25 行

- 索引器展开 **274**。
- `material_source_kind` 4、`VerifiedSnapshot` 13（材料值类型搬到这里，`doc_snapshot` 反向 import）。
- `_load_drawing` + `_candidate` 闭包 **55**（从 `doc_snapshot` 搬入，参数是会话鸭子类型，
  不 import `doc_snapshot`，避免环）。
- `upstream_material_excerpts` **25**、`resolve_cross_drawing_pins` **30**（从会话方法改成
  接收会话的函数）。
- 头部/imports ~15。
- 合计 **416**；把 `_load_drawing` 的重复错误分支并成一个 helper 可到 **~395**。

### 2.3 `doc_snapshot` → ~332 行

- 642 − `_load_drawing`55 − excerpts25 − cross30 − shard73 − `VerifiedSnapshot`13 = **446**。
- 再把会话方法 `latest_drawings`（约 65）、`coverage_documents`（约 25）、
  `verify_milestone_confirmed`（17）搬去 `review_checks`（接收会话）→ **339**。
- `review_checks` 1672 + 107 = **1779 ≤ 1817**。

### 2.4 依赖方向（不产生环）

`doc_snapshot → doc_materials`（索引器、`VerifiedSnapshot`、`load_drawing`）；
`doc_delta` 不 import 任一快照模块；`review_checks → {doc_facts, doc_delta, doc_snapshot, doc_materials, doc_review}`。

## 3. 13 项行为红灯（未修完）

`tests.test_doc_review_run` → `Ran 38 tests ... FAILED (failures=13)`。

| 组 | 测试 | 当前现象 / 根因定位 |
|---|---|---|
| 前驱/继承（7） | `test_delta_confirmed_milestone_round_trip`、`test_delta_coverage_needs_prior_evidence`、`test_delta_equivalent_repin_with_valid_task_traces`、`test_delta_middle_hop_changed_slice_only`、`test_delta_prior_replay_requires_historical_facts`、`test_conflicting_same_rev_prior_bindings_rejected`、`test_missing_raw_does_not_mask_exec_conflict_or_io_error` | 重放前报时继承行被判 `来源元数据残缺`：`verify_inherited_src=_verify_edge` 里 `_ensure_anc(rev)` 只查 `node_cache`，而祖先只是 `mid_cache` 里的快照节点（缺 `report/ref/verified/origin_by_pair`），于是返回 False。R32 的 pass 语义来自「祖先由调用方 `prior_chain` 提供为富节点」；R33 需要在 `merge_prior_chain` 后把直接前报的祖先一并构造成富节点，或让 `_verify_edge` 对 mid 节点按「已注册前版 + 项摘要」降级判定（不能改判据，只能恢复旧语义）。`prior_pins_unverifiable`→`prior_evidence_unverifiable` 是 `pins_status` 的输入 upstream 为空导致，同源。 |
| 操作视图（3） | `test_axes_and_registry_share_operation_view`、`test_operation_reads_with_provisional_history`、`test_merged_prior_outcomes_are_cached` | 仍有 2 次 `verified_events()`（provisional 夹具 ARCH 完整性读 4 次）。第二个调用点未定位到唯一一处；需在 `document_receipt_inputs` 全路径审计 `operation.…` 之外是否还有 `review_store.*`/`Ledger(` 调用。 |
| 结构/预算（2） | `test_document_fact_boundaries`、`test_document_module_budgets_and_diagnostics` | AST 规则口径需收窄到 `review_store.*`（`operation.registered_revisions` 不是读盘 helper）；行数按 §2 搬运后才绿。 |
| 事实入口（1） | `test_verified_machine_facts_on_all_entries` | ARCH 内容哈希篡改已阻断，但错误码是 `E_RUBRIC_FACTS_UNREADABLE`；按裁定应收敛为 `E_REVIEW_RECORD_STALE`（在 `_scope_and_pins`/`plan_state` 的 ARCH 取块处把「注册内容哈希不符」映射成 stale）。 |

## 4. 已转绿的 3 项新红灯

- `test_snapshot_outcomes_and_binding_order`（三态 + 失败绑定不升级）
- `test_failed_binding_does_not_escalate_cache`（R34①）
- `test_standalone_replay_checks_exec_materials_before_raw`（R34②，`.raw` 零读）

## 5. 收尾门禁状态

- `tests.test_doc_review_run`：**38 项 13 红**，未过。
- 6 组关联回归 159 项：**未执行**（文档测试未全绿）。
- `git diff --check`：**未执行**（同上）。
- `arch check`：按已知边界预期红，不计入本轮。

## 6. 下一轮可执行顺序（建议）

1. 按 §2 一次性完成 `doc_materials` 拆分（纯搬运 + 展开，不改语义），先让两个预算测试转绿；
   同时把 AST 口径收窄到 `review_store.*`。
2. 修前驱/继承组：在 `document_receipt_inputs` 归并后，为直接前报的祖先构造富节点
   （复用 `verify_node` + `_remember_node`），使 `_verify_edge` 恢复 R32 的 pass 语义；
   `pins_status` 传入祖先 `upstream`。
3. 定位第 2 个 `verified_events()` 调用点并消除。
4. 事实入口错误码映射为 `E_REVIEW_RECORD_STALE`。
5. 全绿后跑 159 项关联回归与 `git diff --check`，再写最终 `report-r33.md`。

本轮未改账本/ARCH/图纸/`reviews/`，未 commit，未自发评审。
