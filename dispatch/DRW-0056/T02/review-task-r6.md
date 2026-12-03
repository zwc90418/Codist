# DRW-0056 / T02 自评审复审（R6：按独立调查重做 delta 继承）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02（「文档执行与逐项证据」，对应 `prd/PRD-0001.md` `REQ-208`/`AC-234`、`drawings/DRW-0056.md` T02 及 `W-04`）是否彻底落实 `dispatch/DRW-0056/T02/prompt-repair.md` 的 **7 条必做项**与 `dispatch/M10/investigation-doc-delta.md` 的全部修复清单，无新回归、绕路或架构违例。

## 本任务写集与边界（请仅评写集，工作区中 0058/0059 改动不在范围）

- 写集：`src/codist/doc_review.py`（399/400）、`src/codist/review_model.py`（615/616）、`src/codist/milestones.py`（934/948，零改动）、`src/codist/review_checks.py`（1739/1817，仅改动 1249 行之后 DRW-0056/T02 区域）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`、`src/codist/review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**` 均未改；不新增事件类型。
- **单向依赖**：`doc_review.py` 只依赖 `canonical`/`review_rubric`/`review_schema`/`review_channel`，不反向导入 `review_checks`、`review` 或 `channel_adapter`。

## 7 条必做项与调查修复清单（请逐项源码复核）

1. **三类分流（`review_checks._check_prior_inputs`、`doc_review._validated_inherited` / `run_document_review`）**：
   - 宿主基于最近已注册前版基线先将 scope 分为三类：`delta_current`（新增/真变化 → 本轮审）、`inherited`（未变且继承证据全通过 → 继承并留出处）、`delta_missing`（未变但无前报/前报失真/非 clear/中间跳变化 → 记 `missing` + 原因、不进 `pending`、不进顶层 `coverage`）。
   - `prior_report=None` 或坏前报时，即便模型在答卷里主动答全未改项，`_score_shard_items` 按 `expected_keys`（仅 `pending`）拒绝越界补答，未改项仍保持 `status="missing"` + 具体原因，绝不被洗成 `current` 或进入顶层 `coverage`。
2. **两层快照（`doc_review._assemble_bundle`、`review_checks._baseline_block_for` / `_verify_prior_identity` / `document_receipt_inputs`、`review_model._draft_hash`）**：
   - 第一层原文字节（`kind/id/rev/path/sha256/bytes_len`）按内容哈希保存在证据包 `snapshots/{sha256}.raw` 并绑定在 `receipt.snapshot`，`verify_document_receipt(require_execution=True)` 强制要求 `snapshot` 存在且与 `raw` 逐字节一致；`_verify_prior_node` 在未显式传 `prior_artifact_raw` 时从证据包回读并核验。
   - 第二层从原文解析出的机器块按制品自身算法与注册事实对账；图纸正式 JSON 投影 `codist/drawing-json@1` 在 `document_receipt_inputs`、`_verify_prior_identity`、`review_model._draft_hash` 均被拒绝作为受评正文或正文哈希；`_baseline_block_for` 对图纸走 `require_text=True`（归档正文读取路径），不拿投影替代正文。
3. **收据链与历史机器事实重放（`doc_review._assemble_bundle`、`review_checks._verify_shard_executions` / `_facts_valid` / `verify_document_receipt`）**：
   - 证据包保存 `facts_file`（`codist/doc-review-facts@1`）、`exec`（`codist/doc-review-exec@1`）、`receipt`、`shards`、`answers`、`snapshots`。
   - `verify_document_receipt` 强制核对 `facts_file` 存在、与候选快照一致、通过 `_facts_valid` 口径校验，并用历史 `replay_facts` 重算每片 `prompt_sha256` 及重跑 rubric；同时从原答卷重建 `findings`、`rubric` 以及 ARCH 的 `coverage.lines`，防止原答卷缺失而主报告补出。
   - 宿主受信校验：`trusted_exec_sha256` 拦截全副本同时重绑；`author_channel` 拦截同 worker 双方自报独立。
   - 继承出处 `inherited_from` 完整包含 `artifact_rev`、`artifact_sha256`、`report_sha256`、`receipt_sha256`、`shard_sha256`、`item_digest`。
4. **逐边转移与 A→B→A 防跳（`review_checks._hops_preserve_item` / `_verify_prior_node` / `_check_prior_inputs`）**：
   - delta 基线固定取最近已注册前版 `max(prev_revs)`，独立于调用者传入的 `prior_report`；`A→B→A` 场景下 rev3 相对 rev2 的变化归入 `delta_current`，不得跳到 rev1 继承。
   - 直连继承与递归 `_verify_edge` 均经 `_hops_preserve_item` 逐边检验所有中间已注册版本：两端项摘要相等 + `_pins_equivalent` 上游消费切片等价 + 来源版严格递减。
5. **里程碑正式确认端到端（`review_checks._verify_prior_identity` / `_baseline_block_for`、`tests/test_doc_review_run.py`）**：
   - 保留受评对象身份 `id == "MILESTONES"`，拒绝 `PLAN_SCHEMA` 混充草案；查账本全部匹配的 `milestones.confirmed`（`object == {"kind": "milestone", "id": "PLAN", "rev": p_rev}`），要求唯一且匹配 `plan_digest`。
   - `test_delta_confirmed_milestone_round_trip` 使用完整 REQ 分配与合法 `scale_hint`、将 `doc_review` 产出的 `reviews/MILESTONES.rev1.review.json` 送入真实 `milestones.main(["confirm", ...])`（非手写事件），覆盖摘要匹配可继承、只改 `plan_digest` 报 `E_REVIEW_RECORD_STALE`、删证据包旧原文列缺口。
6. **等价换钉与生产投影夹具（`review_checks._doc_scope_pins` / `_item_digests`、`tests/test_doc_review_run.py`）**：
   - 图纸先校验全部任务 `traces.prd == 顶层 prd`（不一致直接 `E_REVIEW_RECORD_STALE`），再在 `_item_digests` 中将重复的 `traces.prd` 身份从业务行摘要剥离，使合法同步换钉且消费切片等价时可继承、切片变化时不可继承。
   - 测试 `_register_drawing` 改用生产投影 `drawing_registry.artifact_bytes(block)` + 归档正文。
7. **测试清理与 8 条新增测试（`tests/test_doc_review_run.py`）**：
   - 保留全部 8 个注册入口方法名与 AC-233/AC-234 业务断言；删除 `inspect.signature` 参数名、AST helper 自测、硬编码提示词字串、`>4`/`>2`/`>10` 片常数及按 `TRANSPORT_WRAPPER_RESERVE` 倒推常数。
   - 新增并由 C-03 同步覆盖 8 条独立测试：`test_delta_missing_prior_keeps_unchanged_rows_missing`、`test_delta_reverted_item_cannot_skip_registered_predecessor`、`test_delta_confirmed_milestone_round_trip`、`test_delta_drawing_projection_is_not_source`、`test_delta_equivalent_repin_with_valid_task_traces`、`test_delta_middle_hop_changed_slice_only`、`test_delta_prior_replay_requires_historical_facts`、`test_delta_rebound_bundle_needs_trusted_execution`。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run.DocReviewRun.test_delta_coverage_needs_prior_evidence`：exit 0
- `tests.test_doc_review_run.DocReviewRun.test_sharded_receipts_rebuild_coverage_within_size`：exit 0
- `tests.test_doc_review_run`（16 tests）：exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 tests）：exit 0
- `codist.arch check arch/ARCH-0001.md --root .`：`review_checks.py` ratchet 已绿（1739 ≤ 1817），仅余 0058/0059 既知项
- `codist.drawing check drawings/DRW-0056.md --root .`：仅余 T03 既知 4 个方法
- `git diff --check`：exit 0
- 行数：`doc_review.py=399/400`、`review_model.py=615/616`、`milestones.py=934/948`、`review_checks.py=1739/1817`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 7 条必做项的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
