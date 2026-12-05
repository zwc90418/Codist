# DRW-0056 / T02 自评审复审（R3）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02（「文档执行与逐项证据」，对应 `prd/PRD-0001.md` `REQ-208`/`AC-234` 与 `drawings/DRW-0056.md` T02 及 `W-04`）对 R2（`dispatch/DRW-0056/T02/astra-r2.md`）全部 **5 条 P1 + 4 条 P2** 的修复是否彻底、无新回归或漏洞。

## 本任务写集与边界（请先核对）

- 写集：`src/codist/doc_review.py`（新，397/400）、`src/codist/review_model.py`（613/616）、`src/codist/milestones.py`（934/948）、`src/codist/review_checks.py`（1793/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`（2090 行，零 diff）、`src/codist/review_transport.py`（391 行，零 diff）。工作区中其他并行任务的改动（如 `closure*`/`ledger_*`/`submit.py`/`supervisor_*`）不在本任务范围。
- **单向依赖**：`doc_review.py` 只依赖 `domain`（`canonical`/`review_rubric`/`review_schema`）和 `io`（`review_channel`），不反向导入 `review_checks`、CLI 模块或 `channel_adapter`；重放与前报校验收敛在权威边界 `review_checks.py`。

## R2 全部 9 项修复对照（请逐项源码复核）

- **R2 P1-1（统一键规则与逐项完整重放）**：
  - `doc_review.py` 抽取共享 `valid_item_key`（拒绝首尾空白键）与 `verify_evidence`（仅接受实际在题面展示的片内行与上游材料行），生成与重放共用同一套规则。
  - `review_checks.verify_document_receipt`：对每条 `covered` 行严格按 `source` 分派——拒绝一切未知 `source`；`source == "current"` 逐项核对原始答卷的 `verdict`/`reason`/`evidence`（且跨答卷禁重复键）并按 `raw` 重建的片内行映射（`_shard_line_maps`）与已展示上游行映射（`_replay_upstream_lines`）重调 `doc_review.verify_evidence`；仅把通过逐项核验的行投影进 `rebuilt`。
  - 测试 C-02/C-04 覆盖首尾空白键拒、篡改分片项 `reason`/`quote`/未知 `source` 拒 `E_REVIEW_RECORD_STALE`。
- **R2 P1-2（逐片执行与答卷一一绑定）**：
  - `review_checks._verify_shard_executions` 从 `content_shards` 派生期望索引 `1..N`，拒绝越界/重复 `shard_index`、拒绝 `ok=True`/`terminal="succeeded"` 矛盾记录、拒绝重复成功尝试；每片要求恰好一条真实只读成功尝试（`ok is True`、`terminal == "succeeded"`、`exit_code == 0`、非模拟有效 `channel`、64 位十六进制 `request_hash` 与 `answer_sha256`）并与对应 `answer_files` 一一绑定，同时保留合法的失败回退尝试。
  - 测试 C-04 覆盖矛盾退出、重复成功尝试、越界 `shard_index` 均拒 `E_REVIEW_RECORD_STALE`。
- **R2 P1-3（前版身份与继承链闭合）**：
  - `review_checks._verify_prior_identity` 核对 `prior_block` 内声明的 `(id, rev)` 与内容哈希（`review_model._draft_hash`）等于 `review_store.registered_content_hash`（即使外部传入 `prior_raw` 也强制校验，杜绝未注册同版草稿冒充已注册前版）。
  - `verify_document_receipt` 对 `source == "inherited"` 强制要求 `1 <= artifact_rev < expected_artifact["rev"]`（拒 `artifact_rev=0`），并要求具备权威继承校验（`expected_inherited` 或 `verify_inherited_src` 至少提供其一，无权威绑定不得盲信 `inherited` 行）；`_check_prior_inputs` 的 `_check_chain` 校验更早继承源的已注册快照 SHA 与项摘要。
  - `doc_review._validated_inherited` 在存在非空 `inherited` 时强制要求正面 `prior_check`（`supplied=True, ok=True, receipt_verified=True`）。
  - 测试 C-03/C-04 覆盖未注册同 ID/rev1 草稿拒、无 `prior_check` 注入 `inherited` 拒、无权威 `expected_inherited` 独立重放拒、`artifact_rev=0` 拒。
- **R2 P1-4（当前 pins 与不可读前版/机器事实 fail-closed）**：
  - `review_checks.document_receipt_inputs` 无条件按文档类型校验必需上游 pin 种类（`arch->prd`、`drawing->prd+arch`、`milestones->prd`）并用 `_verified_pin_map(..., fact_findings, "/input/pins")` 核对当前 pins，错误直接并入候选 findings；存在 `prev_revs` 但 `prev_block` 不可读时记 `E_RUBRIC_FACTS_UNREADABLE`；缺失 `prd_b`/`arch_b` 无条件记错。
  - 测试 C-01 覆盖篡改当前 pin hash、前版损坏不可读均拒，不静默放行。
- **R2 P1-5（题面交付适用上游材料片段并纳入预算与引文核验）**：
  - `review_checks._upstream_material_excerpts` 从已验证上游 pin 对应的真实注册文件读取磁盘字节（`materials[up_path] = 真实磁盘 SHA-256`）并提取带 1-based 精确行号的有界片段（单行截断 160 字符，与 `_replay_upstream_lines` 一致，并防路径穿越）。
  - `doc_review.build_doc_prompt` 将 `UPSTREAM[<path>]:\nL<n>: <txt>` 纳入题面及 `max_prompt_bytes` 预算；`verify_evidence` 与 `verify_document_receipt` 只接受已展示行号的引文（记录在 `receipt["upstream_lines"]`）。
  - 测试 C-01/C-02 覆盖图纸题面实际收到 `ARCH-0001.md` 行号片段、引文指向已展示行通过且重放通过、引用未展示行拒 `forged_evidence`。
- **R2 P2-1（结构错误全部转分类失败，零未捕 `TypeError`）**：
  - `doc_review.decode_doc_answer` 校验每条 finding 的标量字符串字段（`severity`/`status`/`code`/`path`/`message` 等）与 `evidence` 列表元素类型（如 `{"status": []}` 干净判为 `invalid_answer`）。
  - `review_checks._verify_shard_executions` 入口先查 `isinstance(c_shards, list)` 再调用 `len(c_shards)`。
  - 测试 C-02/C-04 覆盖 `findings=[{"status": []}]` 与 `content_shards=5` 返回分类失败、无异常。
- **R2 P2-2（全量交付字节与传输封装后题面严格不越限）**：
  - `doc_review.py` 从 `max_prompt_bytes` 预留 `TRANSPORT_WRAPPER_RESERVE = 256` 字节覆盖 `channel_adapter.py:276-278` 追加的回执指令后缀。
  - `_build_evidence_shards` 对超限单项先降级为有界 `missing` 证据行再打包，并拒绝向 `files` 写入任何超限分片文件。
  - 测试 C-02/C-04 断言真实传给 runner 的封装后 `prompt_file` 字节数 `<= max_prompt_bytes`，超限单项无越限文件交付。
- **R2 P2-3（无碰撞内容寻址）**：
  - `_assemble_bundle` 先序列化最终 `fail_bytes`（含 `at`），再以完整 64 位 SHA-256 命名 `fail_path`；`answers/`、`shards/`、`receipts/` 统一采用完整 64 位内容摘要。
  - 测试 C-01 覆盖同一候选在不同 `at` 发生相同失败产生不同 `failure_path` 且内容无碰撞。
- **R2 P2-4（按尝试精确绑定失败答卷摘要）**：
  - `_execute_shards` 通过 `_tracked_exec` 按 `(channel, provider, model, raw_request_hash)` FIFO 槽位绑定每次真实调用的解码候选摘要，不靠全局平铺列表推配；被跳过解码的超限候选保持 `answer_sha256=None`，不串位窃取后续尝试摘要。
  - 测试 C-01 覆盖“尝试 1 超限跳过解码 + 尝试 2 坏 JSON”时，尝试 1 `answer_sha256 is None`、尝试 2 绑定精确坏 JSON SHA。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run`（8 tests，含 C-01..C-04 与传输前置）：exit 0
- `tests.test_review_channel tests.test_review_run_path`（48 tests）：exit 0
- `tests.test_review_model tests.test_milestones tests.test_milestones_confirm tests.test_m6_review`（111 tests）：exit 0
- `codist.arch check arch/ARCH-0001.md --root .`：exit 0
- `git diff --check`（T02 写集）：exit 0
- 行数：`doc_review.py=397/400`、`review_model.py=613/616`、`milestones.py=934/948`、`review_checks.py=1793/1817`、`review.py=2090(0 diff)`、`review_transport.py=391(0 diff)`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R2 9 项修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
