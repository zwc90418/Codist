# DRW-0056 / T02 自评审复审（R11：回应 R10 全部 3 条 P1 + 4 条 P2）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02 对 R10（`dispatch/DRW-0056/T02/astra-r10.md`）全部 **3 条 P1 + 4 条 P2** 的修复是否彻底、无新回归或绕路。

## 本任务写集与边界（请仅评写集，工作区中 0058/0059 改动不在范围）

- 写集：`src/codist/doc_review.py`（398/400）、`src/codist/review_model.py`（616/616）、`src/codist/milestones.py`（934/948，零改动）、`src/codist/review_checks.py`（1816/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`、`src/codist/review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**` 均未改；不新增事件类型。

## R10 全部 7 项修复对照（请逐项源码复核）

- **R10 P1-1（包装 `.json` 跟随解析器选中的 `machine`/`block`、全深度拒绝重复 JSON 键、跨行引用要求逐行落入区间）**：
  - `review_checks._slice_spans`（L1555–L1574）先用 `json.loads(raw_json, object_pairs_hook=no_dup)` 在全深度检测重复键（任何嵌套对象存在重复键时直接返回 `{}`，`in_slice=False` 保持 `unverifiable`）；对 `is_json=True` 按与 `_parse_doc_block`（L1245）相同顺序解包 `"machine"` → `"block"` 并保留原始 `raw_json` 字符偏移。
  - `review_checks._in_spans`（L1609–L1613）除检查 `quote` 在 `ins` 内且不在 `_sub_spans((ls, le), ins)` 外，还要求 `range(ln, eln + 1)` 每一行均与 `ins` 相交，拦截跨越区间边界的多行歧义引用。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L2937、L2962）新增包装 `.json` 外层诱饵 `requirements` + 内层 `machine.requirements` 反例（验证外层 `_in_spans == False`、内层 `True`，端到端引外层短句归 `prior_evidence_unverifiable`）与同对象重复 `statement` 键反例（归 `prior_evidence_unverifiable`）。
- **R10 P1-2（把实际采用的前报来源 `prior_source{artifact_rev, report_sha256, receipt_sha256}` 写入 `receipt` 与受信 `exec` 文件并重放核对）**：
  - `review_checks._check_prior_inputs`（L1757）在 `prior_check` 返回 `prior_source`；`doc_review._assemble_bundle` / `run_document_review`（L305、L314、L387）将 `prior_source` 同时写入 `receipt` 与 `exec_bytes`（受 `trusted_exec_sha256` 保护）。
  - `review_checks._verify_shard_executions`（L1331）核对 `exec_obj.get("prior_source") == receipt.get("prior_source")`；`_verify_prior_node`（L1704–L1708）校验 `prior_source` 形状并核对 `src_an` 的 `report_sha256` 与 `receipt_sha256`（不匹配即报 `E_REVIEW_RECORD_STALE`）；老包（无 `prior_source` 且 `prompt_format != canonical-json-v2`）保留既有 `prev_r` 回退。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L2989、L3030）新增同 rev1 两份合法 `clear` 报告 A、B（均引同一变化正文、收据不同），rev3 用 A 派全 `current` 无 `inherited_from` 行；rev4 传 A 通过、传 B 拒 `E_REVIEW_RECORD_STALE` 且 `inherited == {}`，同时保留非 `clear` 拒绝断言。
- **R10 P1-3（纯删除里程碑后核实所有保留行的 `after` 均指向候选里程碑，悬空边写阻断 gap）**：
  - `review_checks._milestone_delta_facts`（L1770–L1772）在 `extra_gs` 中合并孤儿需求与悬空 `after` 检查（`for mid, s in sorted(cand_s.items()) for dep in s[1] if dep not in cand_s`），任一非空均置 `provable=False` 并写入 `gaps` 与 `blocking`。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2435）新增纯删除 `M1`（`REQ-01` 已退出 PRD）但 `M2` 仍保留 `after=["M1"]` 反例，断言 `provable=False` 且 `blocking` 含 `M1`/`M2`；保留合法删除独立末端 `M3` 断言。
- **R10 P2-1（里程碑必填行字段 `req_refs` / `after` 缺键与空 `req_refs` 均在首次消费前拒绝）**：
  - `review_checks._check_milestones_shape`（L1513–L1522）要求每行必含 `req_refs`（非空字符串数组）与 `after`（字符串数组），缺失或空 `req_refs` 返回 `E_FIELD_MISSING`，类型错返回 `E_TYPE_MISMATCH`。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2293–L2316）覆盖缺 `req_refs`、缺 `after`、空 `req_refs=[]`、`req_refs=1`、`after=1` 与历史快照 `req_refs=1`。
- **R10 P2-2（非法 PRD `requirements[i].acceptance` 在首次消费前验形，且 `_slice_spans` 对所有嵌套列表字段防 `TypeError`）**：
  - `review_checks.document_receipt_inputs`（L1789）校验 `requirements[i].acceptance` 为字符串数组并返回 `/requirements/<i>/acceptance` `E_TYPE_MISMATCH`；`_slice_spans`（L1556–L1596）用 `ls_of` 保护所有嵌套列表字段迭代。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L2981）验证 `requirements[0].acceptance=1` 时 `_text_info` 不抛异常且 `document_receipt_inputs` 返回 `/requirements/0/acceptance` `E_TYPE_MISMATCH`。
- **R10 P2-3（多跳 delta 跨基线比较与逐跳检查按 revision 共享 `dig_cache`，每节点只算一次项摘要）**：
  - `review_checks._check_prior_inputs`（L1725、L1733）初始化 `dig_cache = {artifact["rev"]: dict(curr_d)}` 并缓存 `base_rev` 与 `prior_node` 摘要，透传给 `_verify_prior_node`（L1697）、`_hops_preserve_item`（L1660）与 `_load_mid_node`（L1658）复用。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3188）按 revision 断言普通 delta（`[1, 2]`）与多跳 delta（rev3 用 rev1 前报、无包 rev2 进逐跳：`[1, 2, 3]`）每版各算 1 次。
- **R10 P2-4（`review_model.identify` 支持可选 `root` 参数并在有仓库上下文处透传）**：
  - `review_model.identify`（L112–L118）增加可选关键字参数 `root: str | Path | None = None` 透传 `_is_confirmed_plan(artifact, root)`，并在 L354/L371/L491 传入 `root=root`。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2284–L2288）向 `review_model.identify(..., root=root)` 传入 `root`。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run`（16 tests）：exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 tests）：exit 0
- `git diff --check`：exit 0
- 行数：`doc_review.py=398/400`、`review_model.py=616/616`、`milestones.py=934/948`、`review_checks.py=1816/1817`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R10 全部 7 项（3 P1 + 4 P2）修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
