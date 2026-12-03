# DRW-0056 / T02 自评审复审（R7：回应 R6 全部 6 条 P1 + 3 条 P2 + 1 条 P3）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02 对 R6（`dispatch/DRW-0056/T02/astra-r6.md`）全部 **6 条 P1 + 3 条 P2 + 1 条 P3** 的修复是否彻底、无新回归或绕路。

## 本任务写集与边界（请仅评写集，工作区中 0058/0059 改动不在范围）

- 写集：`src/codist/doc_review.py`（399/400）、`src/codist/review_model.py`（615/616）、`src/codist/milestones.py`（934/948，零改动）、`src/codist/review_checks.py`（1813/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`、`src/codist/review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**` 均未改；不新增事件类型。

## R6 全部 10 项修复对照（请逐项源码复核）

- **R6 P1-1（授予继承资格强制要求宿主受信执行摘要与作者通道）**：
  - `review_checks._verify_prior_node` 强制要求每个来源节点都具备合法 `trusted_exec_sha256`（64-hex）与合法 `author_channel`（非空 `provider`/`model`），缺一即报 `E_REVIEW_RECORD_STALE`（`/input/prior/trusted_host`），受影响未改行列 `missing`（`prior_evidence_stale`）；递归祖先 `_verify_edge` 与中间节点均走 `_verify_prior_node` 同样强制校验。
  - 测试 `test_delta_rebound_bundle_needs_trusted_execution` 新增省略 `prior_trusted_exec_sha256`、省略 `prior_author_channel` 及省略 `prior_author_channel` 的同 worker `spoof_rep` 反例，全部断言拒绝且未改行列 `missing`。
- **R6 P1-2（确定性题面序列化，消除 `facts_file` 键序重放漂移）**：
  - `doc_review._js` 改为 `json.dumps(obj, ensure_ascii=False, sort_keys=True)`，使生成题面与从 `facts_file` 回读重算的 `prompt_sha256` 逐字节确定性一致。
  - 测试 `test_delta_prior_replay_requires_historical_facts` 新增已确认计划下含真实多键 `impact`（`prd_delta_impact` 产出）的 PRD delta 报告落包后不传 `expected_facts` 直接从 `facts_file` 回读重算通过的正例。
- **R6 P1-3（三类分流成为生成与重放共同遵守的合同）**：
  - 生成端 `doc_review._validated_inherited` 在 `mode == "delta"` 时强制校验 `delta_current`、`inherited`、`delta_missing` 两两互斥且并集等于完整 `scope`，并仅按 `delta_current` 派题；把 `delta_current` 项塞进 `inherited` 时生产者直接拒 `E_REVIEW_RECORD_STALE`。
  - 重放端 `review_checks.verify_document_receipt` 新增 `expected_missing` 参数；给定宿主分流（`expected_inherited`/`expected_missing`）时，拒绝把缺口项标为 `covered`、拒绝把未改可继承项标为本轮 `current`，并用宿主权威分流而非收据自述 `source` 计算 `expected_buckets` 与 `expected_prompts`。
  - 测试更新伪造中跳夹具先断言生产者拒绝伪造分流，再绕过生产者篡改落盘分片验证消费重放拒绝；`test_delta_missing_prior_keeps_unchanged_rows_missing` 新增重放端拦截“未改项/缺口项洗成 current”反例。
- **R6 P1-4（旧答卷引用正文/上游片段变化时不得凭机器块不变继承）**：
  - `verify_document_receipt` 返回 `evidence_by_pair`，`_verify_prior_node` 递归保留每条来源行的原始引文；新增 `_evidence_preserved` 沿每条边核对来源行实际引用片段：当前候选正文已删改/反转该片段时返回 `cur_changed` 并归入本轮 `delta_current`；中间跳已变返回 `mid_changed`、读不到中间原文且片段不在机器块内返回 `unverifiable`（列缺口/拒边）。
  - 测试 `test_delta_prior_replay_requires_historical_facts` 新增 rev1 引文指向 Markdown 正文句子、rev2 反转该句子但保持机器块和 pins 不变的反例，断言该行归 `delta_current`、不在 `inherited`。
- **R6 P1-5（历史未定版跨图依赖不按今天最新版重建）**：
  - 新增 `review_checks._historical_cross_pins` 按账本 `drawing.validated` 事件顺序还原 `(drawing_id, rev)` 注册时点目标图的已注册版本（找不到历史事件或目标图历史版本即 fail-closed 列缺口），供 `_hops_preserve_item` 与 `_check_prior_inputs` 共用；若 `prior_chain` 提供该中间版则优先核验历史节点。
  - 测试 `test_delta_middle_hop_changed_slice_only` 新增未显式定版跨图 `depends_on` 的 `A→B→A` 中间跳反例，断言不误读今天最新版 `A`，目标行不得跳到 rev1 继承。
- **R6 P1-6（正式确认后的里程碑 delta 按受影响里程碑 ID 计算 `to_state` 可证性）**：
  - `review_checks.document_receipt_inputs` 在 `milestones` delta 模式按变更受影响的里程碑 ID 调用 `milestone_to_state_from_root(root_path, mid)` 并聚合结果及 `downstream_drawings`；`milestone_to_state_from_root` 对无顶层 `scope` 的生产 `codist/drawing-json@1` 投影使用 `drawing_registry._scope_from_tasks` 派生覆盖范围。
  - 测试 `test_delta_confirmed_milestone_round_trip` 补齐真实图纸覆盖后跑通合法 rev2 `run_document_review`（`ok=True`、`REQ-01` 为 `inherited`、`REQ-02` 为 `current`）与 `verify_document_receipt` 全量回放通过。
- **R6 P2-1（里程碑候选入口拒绝计划 JSON + 确认事件唯一性）**：
  - `document_receipt_inputs` 对 `milestones` 要求 `block.get("schema") == milestones.SCHEMA`（拒绝把正式计划 JSON 放草案路径）；`_verify_prior_identity` 要求 `len(evs) == 1`（拒绝同 `PLAN/rev` 两条相同 `plan_digest` 的重复确认事件）。
  - 测试 `test_delta_confirmed_milestone_round_trip` 新增两项反例均拒 `E_REVIEW_RECORD_STALE`。
- **R6 P2-2（多跳历史里程碑中间版优先读证据包并核该版 `plan_digest`）**：
  - `_hops_preserve_item` 优先通过 `_verify_prior_node` 核验 `prior_chain[mr]`（且 `_check_prior_inputs` 缓存已验证的 `node_cache[p_rev] = node`，`_verify_edge` 先查 `cache`）。
  - 测试 `test_delta_confirmed_milestone_round_trip` 新增 4 代里程碑 `rev1→rev2→rev3→rev4`（`plan.milestones.json` 已被 rev3 覆盖）带 `prior_chain={2, 3}` 成功继承 `REQ-01` 的正例。
- **R6 P2-3（缓存节点项摘要与相邻边 pin 等价性，避免逐项重复全量计算）**：
  - `_hops_preserve_item` 在每个节点元组缓存一次 `_item_digests`，并在 `edge_cache[(r1, r2)]` 缓存每条相邻边的 `_pins_equivalent` 结果，逐项验边仅做查表与引文核对。
- **R6 P3（删除残留固定提示词断言）**：
  - 删除 `tests/test_doc_review_run.py` 中 `assertNotIn("完整三栏 JSON", seen_prompts[0])`。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run.DocReviewRun.test_delta_coverage_needs_prior_evidence`：exit 0
- `tests.test_doc_review_run.DocReviewRun.test_sharded_receipts_rebuild_coverage_within_size`：exit 0
- `tests.test_doc_review_run`（16 tests）：exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 tests）：exit 0
- `codist.arch check arch/ARCH-0001.md --root .`：`review_checks.py` ratchet 已绿（1813 ≤ 1817），仅余 0058/0059 既知项
- `git diff --check`：exit 0
- 行数：`doc_review.py=399/400`、`review_model.py=615/616`、`milestones.py=934/948`、`review_checks.py=1813/1817`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R6 全部 10 项修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
