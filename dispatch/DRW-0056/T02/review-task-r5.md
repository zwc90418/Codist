# DRW-0056 / T02 自评审复审（R5）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02（「文档执行与逐项证据」，对应 `prd/PRD-0001.md` `REQ-208`/`AC-234` 与 `drawings/DRW-0056.md` T02 及 `W-04`）对 R4（`dispatch/DRW-0056/T02/astra-r4.md`）全部 **5 条 P1 + 2 条 P2** 的修复是否彻底、无新回归或漏洞。

## 本任务写集与边界（请先核对）

- 写集：`src/codist/doc_review.py`（新，398/400）、`src/codist/review_model.py`（613/616）、`src/codist/milestones.py`（934/948）、`src/codist/review_checks.py`（1809/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`（2090 行，零 diff）、`src/codist/review_transport.py`（391 行，零 diff）。工作区中其他并行任务的改动不在本任务范围。
- **单向依赖**：`doc_review.py` 只依赖 `domain`（`canonical`/`review_rubric`/`review_schema`）和 `io`（`review_channel`），不反向导入 `review_checks`、CLI 模块或 `channel_adapter`。

## R4 全部 7 项修复对照（请逐项源码复核）

- **R4 P1-1（真实已确认里程碑前报可继承 + `event.object` 查 `plan_digest`）**：
  - `review_checks._verify_prior_identity` 保留候选报告 `id == "MILESTONES"`（同时兼容 `PLAN`），查账本 `milestones.confirmed` 事件的 `e.get("object") == {"kind": "milestone", "id": "PLAN", "rev": p_rev}` 并核对 `payload.plan_digest`。
  - 测试 C-03 用同一份真实 `MILESTONES` rev1 候选报告分别验证：**已确认且 `plan_digest` 匹配时 rev2 成功继承 `REQ-01`（不继承新增 `REQ-02`）；仅 `plan_digest` 不匹配时拒 `E_REVIEW_RECORD_STALE` 且 `inherited == {}`**。
- **R4 P1-2（多跳继承逐跳核对项摘要相等 + 相关上游切片等价）**：
  - `review_checks._pins_equivalent` 由直连前报与多跳 `_verify_chain` 共用。
  - `_verify_chain(pair, src, cur_rev, cur_blk, cur_pmap)` 每一跳都同时校验：① `_item_digests(kind, cur_blk)[pair] == src["item_digest"] == _item_digests(kind, a_blk)[pair]`（继承方与祖先项摘要必须一致）；② `_pins_equivalent(root, kind, cur_blk, cur_pmap, a_pmap)`（中间跳相关上游切片必须等价）；并把 `a_blk, a_pmap` 递归传入更早跳。
  - 测试 C-03 新增两条三代中间跳反例：**① PRD `rev1(A) -> rev2(改为 B 却伪称继承 rev1) -> rev3(B)` 拒 `E_REVIEW_RECORD_STALE`；② 图纸 `rev1(钉 PRD rev1) -> rev2(钉改过 REQ-01 的 PRD rev2 却伪称继承 T01) -> rev3` 拒 `E_REVIEW_RECORD_STALE`**。
- **R4 P1-3（从原始答卷重建 `findings`/`rubric` 并核验通过结论）**：
  - `review_checks._verify_shard_executions` 遍历解码后的原始答卷重建去重 `merged_findings` 与递归合并 `merged_rubric`（检测冲突）。
  - `verify_document_receipt` 校验无跨分片冲突、`report["findings"] == merged_findings`、`report["rubric"] == merged_rubric`、`conclusion` 与 `merged_findings` / covered `verdict == "finding"` 一致，并在报告声明通过结论时重跑 `doc_review._run_rubric` 确认无 `severity == "block"` finding。
  - 测试 C-03 覆保留含阻断 finding 的原答卷、删除报告 `findings` 并重绑收据将结论改为 `pass` → 拒 `E_REVIEW_RECORD_STALE` 且 `inherited == {}`。
- **R4 P1-4（独立宿主执行事实文件 + 全 8 字段证明绑定 + 精确 `prompt_sha256` 重算）**：
  - `doc_review.py` 在每片成功证明写入 `shard_index`/`channel`/`provider`/`model`/`group_index`/`read_only`/`request_hash`/`prompt_sha256`，并落盘独立宿主执行事实文件 `exec/{sha}.json`（schema `codist/doc-review-exec@1`），以 `exec_path`/`exec_sha256`/`exec_bytes_len` 绑定在 `report.input.doc_receipt` 中。
  - `review_checks._verify_shard_executions` 校验宿主 `exec` 文件与 `exits`/`reviewers`/`artifact` 一致、8 字段逐片匹配 `reviewers[idx - 1]`、`report.reviewer.channel == reviewers[-1]`，且传入 `expected_facts` 时逐片重算 `build_doc_prompt` 比对 `prompt_sha256`。
  - 测试 C-04 覆 `codex->agy` 合法通道互换、替换另一合法 64-hex `request_hash`、替换 `prompt_sha256`（含同改 `receipt+exec+reviewers` 后被 `expected_facts` 重算检出）均拒 `E_REVIEW_RECORD_STALE`。
- **R4 P1-5（权威 `pins` 与完整 `materials` 精确相等比较）**：
  - `review_checks._replay_upstream_lines`：`root` 路径从 `raw` 解析的 `cur_block` 用 `_doc_scope_pins` 独立算出 `auth_pins`（不信任待验收据的 `pins`），与 `receipt.pins`、`report.input.pins` 精确比较，并用 `_upstream_material_excerpts` 重算完整 `{art_path: art_sha, **exp_mats}` 与 `report.input.materials` 精确相等比较；`upstream_excerpts` 路径同样校验 `report.input.materials` 包含候选及所有已展示上游材料摘要（传 `expected_materials`/`expected_pins` 时作精确相等比较）。
  - 测试 C-01 覆清空图纸收据 `pins`/`upstream_lines` 在 `root` 重放拒 `E_REVIEW_RECORD_STALE`、`upstream_excerpts` 路径删上游材料哈希同拒 `E_REVIEW_RECORD_STALE`。
- **R4 P2-1（成员检查与分片边界前先校验类型，杜绝 `TypeError`）**：
  - `review_checks._check_content_shards` 对 `index`/`total`/`start_byte`/`end_byte` 先验非布尔 `int`（拒绝 `start_byte: 0.0`）；`_verify_shard_executions` 对 `channel`/`read_only` 先验 `isinstance(..., str)` 再查闭集（拒绝 `channel: []`、`read_only: {}`）。
  - 测试 C-04 覆 `channel=[]`、`read_only={}`、`start_byte=0.0` 均返回带字段路径的 `E_REVIEW_RECORD_STALE` 且零未捕异常。
- **R4 P2-2（取消 64B 虚拟题头提前放弃与固定 8 次上限 + 跨片截断键按字节偏移归片）**：
  - `doc_review.shard_text` 允许 `max_bytes >= 16`；`assign_pending_buckets(..., text)` 在键被片界切断时按原文首现字节偏移归入正确分片（生产与重放共用）；`_execute_shards` 基于最小真实题头（`1/1`）用 `while True` 严格收敛到 `over <= 0` 或最小不可再分单元（`16B`）。
  - 测试 C-04 覆 `effective_limit - min_hdr == 56 (< 64)` 正常拆分通过且全题面不越限。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run`（8 tests，含全部 R4 新增正反例）：exit 0
- `tests.test_review_channel tests.test_review_run_path`（48 tests）：exit 0
- `tests.test_review_model tests.test_milestones tests.test_milestones_confirm tests.test_m6_review`（111 tests）：exit 0
- `git diff --check`（T02 写集）：exit 0
- 行数：`doc_review.py=398/400`、`review_model.py=613/616`、`milestones.py=934/948`、`review_checks.py=1809/1817`、`review.py=2090(0 diff)`、`review_transport.py=391(0 diff)`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R4 7 项修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
