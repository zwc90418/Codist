# DRW-0056/T02 R33 · 阻塞报告（预算与行为未收口）

- 图纸：`DRW-0056` rev3（`drawing_hash=1472479f…`），判定 `rewrite-module-map`。
- 结论：**本轮未完成，不能提交验收。** 结构重切已落到代码上（新 `doc_facts`、操作会话、纯证明端），但
  `tests.test_doc_review_run` 当前 **38 项中 13 项失败**，且 2 个模块超出 400 行硬顶。按合同
  「被合同卡住就写 blocked-r33.md 并点名文件与上限，不许压行凑数」，先交阻塞报告。
- 时间：2026-12-03（America/New_York）。

## 1. 卡在哪两条合同上

### A. 行数硬顶：重切后的物理行放不进 400 行

| 文件 | 上限（目标） | 实测 | 结论 |
|---|---:|---:|---|
| `src/codist/doc_facts.py`（新建） | 400（340–390） | **389** | 达标；0 分号 |
| `src/codist/doc_snapshot.py` | 400（360–395） | **642** | **超 242**；0 分号 |
| `src/codist/doc_delta.py` | 400（350–395） | **378** | 行数达标；索引器保留 R32 压缩式，**25 个语句分号** |
| `src/codist/doc_review.py` | 400（365–395） | **367** | 达标（既有风格 44 个分号） |
| `src/codist/review_checks.py` | 1460（硬顶 1817） | **1672** | **超 212** |
| `src/codist/review_store.py` | ≤1202（锚 1293） | **1148** | 达标 |
| `src/codist/review_model.py` | ≤616（净增 ≤0） | **613** | 达标 |
| `src/codist/milestones.py` | ≤948（目标 860–900） | **874** | 达标 |

**为什么放不下（可复核的算术）**

- `doc_snapshot` 的 R32 版本是 **400 行 + 69 个语句分号**。调查的估算「只展开分号即到 469 行」属实。
  本轮把会话、三态读、注册表/事件视图缓存、`.raw` 凭据、计划首读、图纸候选/归档、里程碑确认全部按
  正常排版展开后是 642 行；`doc_delta` 的纯索引器（`_slice_spans`/`_text_info`）若同样展开是 283 行，
  而 `doc_delta` 其余纯证明内容是 254 行，两者相加 **537 > 400**。
- 因此索引器目前**保留 R32 的压缩实现**（25 个分号）。这不是新写的压行，但确实违反本轮
  「新模块不得有语句分号」的验收口径；我没有通过删代码或继续压行来凑数。
- `review_checks` 在移出六段事实派生（443 行）后加入节点验证编排、`_norm_evidence`、`build_window_span`、
  公开适配入口，实测 1672。要回到 1460 需要再搬走约 212 行，而唯一还有余量的模块是 `doc_facts`
  （389，只剩 11 行）与 `review_store`（1148，54 行），都装不下。

**可执行下一步（需督导裁定其一）**：

1. 把 `doc_snapshot` 的「图纸候选/归档解析 + 上游摘录 + 跨图 pin」拆到**第二个新 service 模块**
   （暂名 `doc_materials`，≤400），`doc_snapshot` 只保留会话/三态/注册核验；同时把
   `build_window_span`/`_attribute_for_vis`/`item_digests` 移回 `doc_delta` 并展开。这样 4 个模块
   才能同时落在 400 内。
2. 或者把 `doc_snapshot`/`doc_delta`/`review_checks` 的硬顶按真实内容重新标定（例如
   `doc_snapshot ≤ 680`、`review_checks ≤ 1700`），并登记为 R34 的 ratchet 基线。
3. 不接受「继续压行」：R32 的教训正是压缩掩盖了取数权旁路。

### B. 行为未收口：13 项红灯

当前 `tests.test_doc_review_run` 结果：`Ran 38 tests ... FAILED (failures=13)`。

**新增红灯里已经转绿的**：

- `test_snapshot_outcomes_and_binding_order`（三态 + 失败绑定不升级）
- `test_failed_binding_does_not_escalate_cache`（R34①）
- `test_standalone_replay_checks_exec_materials_before_raw`（R34②：`.raw` 零读）

**仍然红的（按根因分组）**：

| 组 | 失败测试 | 现象 |
|---|---|---|
| 前驱/继承节点 | `test_delta_confirmed_milestone_round_trip`、`test_delta_coverage_needs_prior_evidence`、`test_delta_equivalent_repin_with_valid_task_traces`、`test_delta_middle_hop_changed_slice_only`、`test_delta_prior_replay_requires_historical_facts`、`test_conflicting_same_rev_prior_bindings_rejected`、`test_missing_raw_does_not_mask_exec_conflict_or_io_error` | 重放继承行被判「来源元数据残缺」；同版双源冲突未在归并层拒绝；hop 状态从 `prior_pins_unverifiable` 退化成 `prior_evidence_unverifiable` |
| 操作视图 | `test_axes_and_registry_share_operation_view`、`test_operation_reads_with_provisional_history`、`test_merged_prior_outcomes_are_cached` | 一次操作仍有 **2 次** `verified_events()`（provisional 夹具读到 ARCH 4 次，目标 2 次）；节点失败结果缓存未完全收口 |
| 结构/预算 | `test_document_fact_boundaries`、`test_document_module_budgets_and_diagnostics` | 见 §1；另有 AST 规则口径需要与实现对齐（例如 `operation.registered_revisions` 被测试当成读盘 helper） |
| 事实入口 | `test_verified_machine_facts_on_all_entries` | ARCH 内容哈希篡改已阻断，但错误码落在 `E_RUBRIC_FACTS_UNREADABLE`；计划首读与 `arch_candidates` 用例的断言还需按新错误码收敛 |

## 2. 已完成且可复核的部分

- 新建 `doc_facts`（389 行、0 分号）：PRD 遗漏/影响面、ARCH 候选、里程碑 `to_state`、计划投影、
  scope/pins、历史跨图 pin；整模块无 `Path`、无 `open/read_*/exists/is_file/glob`、无 `Ledger`、
  不接收 `root`/reader/会话/账本参数（AST 断言已写进 `test_document_fact_boundaries`）。
- `doc_snapshot.SnapshotSession` 成为唯一物理读点：`ReadResult(ok/missing/io_error)` 三态；
  `events()`/`registry()`/`plan()` 每操作一次；`verified_snapshot` 的首次装载与命中共用
  `_admit`（先核绑定再升级 `raw_trusted`，失败不污染缓存）；`SealedBytes`/`seal_prior_bytes` 是
  `.raw` 的唯一凭据构造点，`read_prior_bytes` 是唯一的 `.raw` 读取出口。
- `doc_delta` 纯证明端：`prove_hops`/`hop_objects_status`/`pins_status`/`validated_inherited`
  不再收 `Path`/会话/账本；索引器保留压缩式（见 §1A）。
- `review_checks`：`merge_prior_chain` 是 `prior_chain` 的唯一入口（先验整表键与节点身份，
  再合并单侧字段、拒双侧矛盾）；`_remember_node` 是节点缓存的唯一写者；`verify_node`/
  `prove_hops` 接缝已落地；P1-2 的「摘录提前返回」已删除（有会话就先逐件核整件字节）；
  R34② 的 exec 材料形状前置检查已加。
- `review_store`：`registry_document`/`registry_entry_from`/`ledger_hash_from_events`/
  `content_hash_from_facts` 抽出，`read_registered_bytes`/`verify_registered_bytes` 复用一次注册投影；
  P3-6 的坏 JSON 诊断改用换行归一视图（`_verify_content_bytes`），`_verify_content_bytes` 不再持 root。
- `milestones` 874：解析/计划投影/scope/pins 委托 `doc_facts`，公开名字与错误契约不变。
- `review_model` 613：`stage_from_events` 与 `candidate_axes(events=…, registered_revisions=…)` 落地。

## 3. 红灯证据与复现

- 施工前红灯（R32 代码）：`dispatch/DRW-0056/T02/evidence-r33-red.txt`（9 项全红，含
  provisional 夹具 16 次 ARCH 完整性读、`arch_candidates` 坏投影放行、双源冲突放行、`.raw` 先读）。
- 当前状态复现：

```
$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run -v
# Ran 38 tests ... FAILED (failures=13)
```

- 当前 `git diff --check` 与关联回归（`tests.test_review_channel …`）**未执行**：文档执行测试未全绿前
  跑关联回归没有意义；这是本轮的剩余门禁。

## 4. 点名文件与上限（给督导的下一步）

1. `src/codist/doc_snapshot.py` 642 → 上限 400：需要拆出材料子模块或重标定（见 §1A 选项 1/2）。
2. `src/codist/review_checks.py` 1672 → 上限 1460：同上；或把 `document_receipt_inputs` 的编排段
   再拆一层。
3. `src/codist/doc_delta.py` 378 行但 25 个分号：索引器 283 行展开后必然超 400；需与 §1A 的
   模块图一并重排。
4. 行为：7 个前驱/继承用例 + 3 个操作视图用例 + 2 个结构用例 + 1 个事实入口用例，按 §1B 分组修。

我没有改图纸/账本/ARCH/`reviews/`，没有 commit，也没有为了转绿删除断言或继续压行。
