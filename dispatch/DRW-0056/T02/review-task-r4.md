# DRW-0056 / T02 自评审复审（R4）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02（「文档执行与逐项证据」，对应 `prd/PRD-0001.md` `REQ-208`/`AC-234` 与 `drawings/DRW-0056.md` T02 及 `W-04`）对 R3（`dispatch/DRW-0056/T02/astra-r3.md`）全部 **5 条 P1 + 4 条 P2** 的修复是否彻底、无新回归或漏洞。

## 本任务写集与边界（请先核对）

- 写集：`src/codist/doc_review.py`（新，391/400）、`src/codist/review_model.py`（613/616）、`src/codist/milestones.py`（934/948）、`src/codist/review_checks.py`（1809/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`（2090 行，零 diff）、`src/codist/review_transport.py`（391 行，零 diff）。工作区中其他并行任务的改动（如 `supervisor_bundle.py`/`closure*`/`ledger_*`/`submit.py`）不在本任务范围。
- **单向依赖**：`doc_review.py` 只依赖 `domain`（`canonical`/`review_rubric`/`review_schema`）和 `io`（`review_channel`），不反向导入 `review_checks`、CLI 模块或 `channel_adapter`。

## R3 全部 9 项修复对照（请逐项源码复核）

- **R3 P1-1（执行重放强制原文 `raw` + 按分片分配复核原始答卷全部键）**：
  - `review_checks.verify_document_receipt` 在 `require_execution=True` 且 `raw is None` 时立即返回 `E_REVIEW_RECORD_STALE`（没有原文绝不声明已重放）。
  - 抽取共享 `doc_review.assign_pending_buckets` 与 `doc_review.shard_line_maps`：重放端先核证据分片并筛出已验证 `inherited` 项，再从权威 `scope - verified_inherited` 与正文分片重建每片 `expected_buckets`，在 `_verify_shard_executions` 逐条校验原始答卷每个键必属该片 `allowed_keys` 且不重复；即使多余未知键未收入证据分片也一律拒 `E_REVIEW_RECORD_STALE`。
  - 测试 C-04 覆 `raw=None` 拒、原始答卷夹带 `REQ-999` 即使证据分片不收录仍拒 `E_REVIEW_RECORD_STALE`。
- **R3 P1-2（真实只读通道/凭据/执行证明绑定 + 独立 `prompt_sha256`）**：
  - `doc_review.py` 导出闭集 `REAL_READONLY_CHANNELS = {"codex", "agy", "custom-cli"}`、`READONLY_PROOFS = {"argv", "declared"}`；每条尝试记录单独写 `prompt_sha256`，不再用 `prompt_sha` 冒充缺失的 `request_hash`。
  - `review_checks._verify_shard_executions` 对每片唯一赢家强制校验 `channel in REAL_READONLY_CHANNELS`、`read_only in READONLY_PROOFS`、`group_index`/`provider`/`model`、真实 64-hex `request_hash`/`answer_sha256`，并与 `receipt["independence"]["reviewers"][idx - 1]` 逐片交叉匹配。
  - 测试 C-01 覆 pre-exec `OSError` 留空 `request_hash` 且记 `prompt_sha256`；C-04 覆删 `read_only`、换假通道、改 `reviewers` 均拒 `E_REVIEW_RECORD_STALE`。
- **R3 P1-3（前版里程碑 `plan_digest` 绑定 + 完整递归多跳继承链 + 区分注册内容摘要与受评原文字节摘要）**：
  - `review_checks._verify_prior_identity` 补齐 `kind == "milestones"`：核对 `PLAN` 与账本对应 `milestones.confirmed` 事件的 `payload.plan_digest`（缺或不等即拒 `E_REVIEW_RECORD_STALE`）。
  - `review_checks._check_prior_inputs` 新增 `prior_chain` 与递归 `_verify_chain(pair, src, cur_rev)`：逐跳验证祖先 `report_sha256`、`receipt_sha256`、`artifact_sha256`（受评原文字节 SHA）、`_verify_prior_identity`（已注册内容哈希，不拿 Markdown 字节与 `.json` 封套混比）、递归 `verify_document_receipt`（含原始 `current/clear` 答卷与 `shard_sha_by_pair`）以及 `item_digest`；缺少祖先或任意一跳不可证均 fail-closed 不继承。
  - 测试 C-03 覆 PRD 三代继承（`rev1 -> rev2 -> rev3`：无 `prior_chain` 拒、完整 `prior_chain` 通过并保留 `REQ-01/AC-01`、篡改祖先报告拒）及 `milestones` 未确认草稿前报拒。
- **R3 P1-4（分离最新注册版 delta 事实基线与可选继承前报）**：
  - `review_checks.document_receipt_inputs` 保持 `baseline_block` 严格为最新注册版 `max(prev_revs)`，并在读出后用 `_verify_prior_identity` 校验其注册身份与内容哈希（不可读或篡改即记 `E_RUBRIC_FACTS_UNREADABLE`）；不再用调用者提供的较早前报 `verified_prior_block` 覆盖 `baseline_block`。
  - 测试 C-03 覆 `rev1 -> rev2(改 REQ-02) -> rev3(改回 rev1)` 并传 `rev1` 前报时，`previous_item_digests` 仍精确保持最新注册版 `rev2`。
- **R3 P1-5（重放端独立重算上游展示行清单 + 必需上游材料不可读 fail-closed）**：
  - `review_checks._upstream_material_excerpts` 按稳定序遍历已验证 pins，读盘失败时向 `findings` 写 `E_RUBRIC_FACTS_UNREADABLE` 而非静默跳过。
  - `review_checks._replay_upstream_lines` 在 `root` 或 `upstream_excerpts` 路径均重算权威展示清单并与 `receipt["upstream_lines"]` 及 `report.input.materials` 精确比对，多加未展示行号一律拒 `E_REVIEW_RECORD_STALE`；无 `root`/`upstream_excerpts` 却声明非空 `upstream_lines` 同拒。
  - 测试 C-01 覆篡改图纸收据 `upstream_lines` 加入未展示行拒 `E_REVIEW_RECORD_STALE`、删除上游注册文件生产端 `ok=False`。
- **R3 P2-1（杜绝坏结构未捕异常）**：
  - `review_checks.verify_document_receipt` 先校验分片 `artifact` 为 `Mapping`、主报告 `coverage` 为 `Mapping` 且四字段均为 `list[str]`（坏结构记 `E_REVIEW_RECORD_STALE` 不当空集合）；`_coverage_view` 亦加 `isinstance(..., list)` 防护。
  - 测试 C-04 覆分片 `artifact=[1]` 与 `coverage.req_refs=5` 返回 `E_REVIEW_RECORD_STALE` 无异常。
- **R3 P2-2（先按局部键分桶再按实际封装预算迭代缩分片）**：
  - `doc_review._execute_shards` 仅用 `assigned=()` 测基础题头 `base_hdr`，再用 `assign_pending_buckets` 迭代收敛 `body_budget` 直到每片实际 `len(prompt_bytes) <= max_prompt_bytes - 256`（仅在基础题头本身超限或不可再分单片超限时失败）。
  - 测试 C-04 覆 100 键（全局键列表超预算）配 `max_prompt_bytes=2400` 正常分片执行、全题面 `<=2400` 且重放通过。
- **R3 P2-3（默认与注入执行路径共用的逐尝试摘要绑定 + 精确 SHA 断言）**：
  - `doc_review._execute_shards` 改为向 `review_channel.readonly_transport` 传入逐尝试 `_per_attempt_prompt(ch_name, _ans_path)` 回调（在 `review_transport.run_readonly` 第 262 行对每次非模拟尝试精确 1-to-1 分配槽位），同时保留默认 `execute=None` 时的 `probe_fallback`。
  - 测试 C-01 对注入路径与默认 `execute=None` 路径均断言 `answer_sha256 == canonical.sha256_hex(bad_payload)` 且默认回退探针确实执行。
- **R3 P2-4（生产与重放共用无损行号映射，支持单独 `\r` 换行）**：
  - `doc_review.shard_line_maps(raw, c_shards)` 基于完整解码文本的 `splitlines(keepends=True)` 精确字节区间与分片求交，与 `shard_text` 在 `\n`/`\r\n`/`\r` 及长行跨片场景 100% 同构。
  - 测试 C-04 新增跨片纯 `\r` 换行文档往返重放用例并验证通过。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run`（8 tests，含全部 R3 新增反例）：exit 0
- `tests.test_review_channel tests.test_review_run_path`（48 tests）：exit 0
- `tests.test_review_model tests.test_milestones tests.test_milestones_confirm tests.test_m6_review`（111 tests）：exit 0
- `git diff --check`（T02 写集）：exit 0
- 行数：`doc_review.py=391/400`、`review_model.py=613/616`、`milestones.py=934/948`、`review_checks.py=1809/1817`、`review.py=2090(0 diff)`、`review_transport.py=391(0 diff)`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R3 9 项修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
