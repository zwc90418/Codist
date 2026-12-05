# DRW-0056 / T02 自评审复审（R2）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02（「文档执行与逐项证据」，对应 `prd/PRD-0001.md` `REQ-208`/`AC-234` 与 `drawings/DRW-0056.md` T02 及 `W-04`）对 R1（`dispatch/DRW-0056/T02/astra-r1.md`）全部 **P1-1..P1-10、P2-1..P2-6、P3-1** 的修复是否彻底、无新回归或漏洞。

## 本任务写集与边界（请先核对）

- 写集：`src/codist/doc_review.py`（新，396/400）、`src/codist/review_model.py`（613/616）、`src/codist/milestones.py`（934/948）、`src/codist/review_checks.py`（1804/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`（2090 行，零 diff）、`src/codist/review_transport.py`（391 行，零 diff）。工作区中其他并行任务的改动（如 `closure*`/`ledger_*`/`submit.py`/`supervisor_*`）不在本任务范围。
- **单向依赖**：`doc_review.py` 只依赖 `domain`（`canonical`/`review_rubric`/`review_schema`）和 `io`（`review_channel`），不反向导入 `review_checks`、CLI 模块或 `channel_adapter`；重放与前报校验统一收敛到权威消费边界 `review_checks.py`（`verify_document_receipt` + `document_receipt_inputs`）。

## R1 逐条修复对照（请逐项源码复核）

- **P1-1（单次读取身份）**：`review_model.py` 新增 `candidate_axes(..., block=block)`（保留 `axes` 原签名不动），`_resolve_target` / `_reject_rewritten` / `_draft_hash` 复用传入的 `block` 绝不二次读盘，并交叉核对路径 ID/rev 与机器块内声明 ID/revision；`review_checks.document_receipt_inputs` 先从 `raw` 解析 `block` 再调 `candidate_axes`。测试 C-01 覆“盘上 rev2、传入被改 rev1”与“.rev2.md 路径配 rev1 块”均拒 `E_REVIEW_RECORD_STALE`。
- **P1-2（全量收据+答卷重放）**：`review_checks.verify_document_receipt(..., raw=...)` 收敛到权威边界：① 若传 `raw` 逐片重算 `content_shards` SHA-256 且非空正文禁空清单；② `_verify_shard_executions` 按 `shard_index` 逐片验证真实成功退出、读取原始 `answer_files` 并校验哈希/长度/JSON/`snapshot_sha256`；③ 本轮项逐项核对 `shard_index`/`answer_sha256` 与原始答卷 `(key, verdict)`；继承项核对 5 项 64-hex 摘要与 `artifact_rev < current`；④ 要求分片项键集合与独立 `scope` **精确相等**（拒绝额外项和漏项）。测试 C-04 覆删原始答卷、缺中间分片执行、改内容片 SHA、空正文清单、夹带 scope 外额外项均拒 `E_REVIEW_RECORD_STALE`。
- **P1-3（前报结论/独立性/项判级从已验证收据核对）**：`review_checks._check_prior_inputs` 在 `mode == "delta"` 时调用 `verify_document_receipt` 校验前报，直接从 `verified["receipt"]` 核 `verdict in PASSING_CONCLUSIONS`、`verdict == conclusion`、`independence.declared is True`（收据+外层双核）、`receipt.pins == prior_report.input.pins`，且仅继承 `status == "covered" and verdict == "clear"` 项；`doc_review._validated_inherited` 防御性复核注入的继承元数据并拒绝未经重放验证的前报。测试 C-03 覆篡改失败前报外层 `conclusion=pass`/`independence_declared=True` 仍拒 `E_REVIEW_RECORD_STALE`。
- **P1-4（图纸跨图 pin）**：抽取 `_resolve_cross_drawing_pins` 由 `_extra_drawing_pins` 与 `_doc_scope_pins` 共用；图纸候选经 `slice_digest.drawing_cross_refs(block)` 提取跨图目标并解析已注册 pin，异常 fail-closed。测试 C-03 覆 `DRW-0002` 跨图依赖 `DRW-0001/T01` 等价升级继承与切片变化不继承两例。
- **P1-5（pin 身份先核注册 hash 再判切片等价）**：新增 `_verified_pin_map` 严格校验 pin 形状、去重、对照 `review_store.registered_content_hash` 及必需集合完整性；同 rev 只比 hash（绝不调 `verify_upstream_pin`），仅跨 rev 且两端已验证真实注册 hash 才调 `slice_digest.verify_upstream_pin`。测试 C-03 覆篡改前报同版 pin hash 拒 `E_REVIEW_RECORD_STALE` 且 `pins_equivalent=False`。
- **P1-6（PRD REQ 摘要纳入关联 AC）**：`review_checks._item_digests` 对 PRD 改用 `slice_digest.req_slice_digest(block, [rid])` 与 `req_slice_digest(block, (), [aid])`，修改关联 AC 判据必然改变所属 REQ 摘要。测试 C-03 覆“只改 AC-01 判据，所属 REQ-01 不得继承”。
- **P1-7（机器事实不可读 fail-closed 传播）**：`document_receipt_inputs` 保留并传播 `prd_omission_candidates` / `_prd_reqdiscuss_omissions`、`prd_delta_impact["problems"]`、`_latest_drawings`、`milestone_to_state_from_root["problems"]`、缺失上游 PRD/ARCH 及跨图 pin 解析错误；`doc_review.run_document_review` 合并 `receipt_inputs["findings"]` 并阻止出具通过候选。测试 C-01 覆损坏 `reqdiscuss/demo/coverage.json` 拒 `E_RUBRIC_FACTS_UNREADABLE`。
- **P1-8（异构分片嵌套 rubric/lines 合并与冲突检测）**：`doc_review._merge_nested` 递归合并嵌套字典并去重列表，叶子冲突记录 `conflicts` 并拒 `E_FIELD_OUT_OF_RANGE`；`model_findings` 规范化去重。测试 C-02 与 C-04 覆分片分别答不同问题合并通过、冲突拒绝。
- **P1-9（全分片独立性）**：`_execute_shards` 收集每片 `shard_proofs`，`run_document_review` 对每个被采用分片分别调 `review_schema.independence_from_proof` 并取全体合取；收据记 `independence.reviewers`。测试 C-02 覆分片 1 作者通道 + 分片 2 独立通道 → `independence_declared=False`。
- **P1-10（按分片实际片内行文本校验引文 + 禁止覆盖已核对 raw）**：`shard_text` 为每片记录精确 `lines` 切片，`_verify_evidence` 对候选文档仅在该片实际展示文本内校验 `quote`；`materials_text` 禁止覆盖 `artifact["path"]` 且其他材料需先通过 `materials` 摘要校验。测试 C-02 覆长行跨片错引拒绝与 `materials_text` 覆盖忽略。
- **P2-1（严格解码与类型校验）**：`decode_doc_answer` 校验 `items`/`findings` 每条均为 `dict`、`rubric`/`coverage` 为 `dict`；`_score_shard_items` 先验 `isinstance(v_val, str)` 再查集合。测试 C-02 覆 `verdict=["clear"]` 与 `findings=["bad"]` 返回失败收据而非异常。
- **P2-2（实际编码字节上限）**：`_execute_shards` 按最坏题面元信息扣减正文预算并在分片内计入 `L{n}: ` 前缀字节，发出前校验实际 `len(prompt_bytes) <= max_prompt_bytes`；`_build_evidence_shards` 校验每个落盘分片 `len(raw) <= max_shard_bytes`，单项超限明确报 `E_FIELD_OUT_OF_RANGE`。测试 C-02/C-04 断言实际题面与分片字节上限及单项超限拒绝。
- **P2-3（最终校验失败重建一致失败收据）**：`review_schema.validate_report` 失败时重新调 `_assemble_bundle(..., ind_ok=False, verdict="fail", host_findings=...)`，保证 `receipt`/`doc_ref`/`report`/`failure_report` 一致。测试 C-02 覆非法 `at` 触发 schema 失败并验证收据与失败报告一致。
- **P2-4（内容寻址无碰撞）**：`answers/`、`shards/`、`receipts/` 均按内容 SHA-256 寻址，同候选重审不同答卷绝不碰撞且可合并同时回读。测试 C-01 验证两次不同答卷合并 `files` 后双向重放通过。
- **P2-5（共享里程碑候选身份）**：`review_model.milestone_candidate_from_revisions` 为 `milestone_candidate`（`milestones.next_rev`）与 `_milestone_target` 共同调用，保留已确认 `PLAN` 回读分支。
- **P2-6（失败尝试摘要保留）**：调用前绑定 `prompt_sha` 填充缺失 `request_hash`，解码失败回调捕获原始字节 SHA 绑定对应 `invalid_answer` 尝试的 `answer_sha256`；无退出码仍记 `None`。测试 C-01 覆启动异常 + 无效答卷校验。
- **P3-1（代码可读性）**：重放验证迁至权威 `review_checks.py` 后，`doc_review.py` 为 **396 行**，消除了 R1 中的 400–500 字符压行。

## 本轮已跑证据（供核对，无需重跑）

- `C-01..C-04` 单跑与 `tests.test_doc_review_run`（8 tests）：全部 exit 0
- `tests.test_review_channel tests.test_review_run_path`（48 tests）：exit 0
- `tests.test_review_model tests.test_milestones tests.test_milestones_confirm tests.test_m6_review`（111 tests）：exit 0
- `codist.arch check arch/ARCH-0001.md --root .`：exit 0；`arch headroom` 写集内无负剩余
- `git diff --check`：exit 0
- 行数：`doc_review.py=396`、`review_model.py=613`、`milestones.py=934`、`review_checks.py=1804`、`review.py=2090(0 diff)`、`review_transport.py=391(0 diff)`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
