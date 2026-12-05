# DRW-0056 / T02 自评审复审（R13：回应 R12 全部 3 条 P1 + 2 条 P2 + 1 条 P3）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02 对 R12（`dispatch/DRW-0056/T02/astra-r12.md`）全部 **3 条 P1 + 2 条 P2 + 1 条 P3** 的修复是否彻底、无新回归或绕路。

## 本任务写集与边界（请仅评写集，工作区中 0058/0059 改动不在范围）

- 写集：`src/codist/doc_review.py`（398/400）、`src/codist/review_model.py`（616/616）、`src/codist/milestones.py`（934/948，零改动）、`src/codist/review_checks.py`（1817/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`、`src/codist/review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**` 均未改；不新增事件类型。

## R12 全部 6 项修复对照（请逐项源码复核）

- **R12 P1-1（受信 `exec` 绑定 `prompt_format`，由受信 `exec` 判定旧包兼容与 `prior_source` 约束）**：
  - `doc_review._assemble_bundle`（L314）将 `"prompt_format": PROMPT_FORMAT` 写入 `exec_bytes`（受宿主 `trusted_exec_sha256` 保护）。
  - `review_checks._verify_shard_executions`（L1323）在 `exec_obj` 含 `prompt_format` 时强制校验 `exec_obj.get("prompt_format") == doc_review.PROMPT_FORMAT` 且 `receipt.get("prompt_format") == exec_obj.get("prompt_format")`，收据删掉或改写 `prompt_format` 直接拒 `E_REVIEW_RECORD_STALE`。
  - `review_checks._verify_prior_node`（L1677、L1701–L1713）读取受信 `exec_p`，以 `has_exec_pf = isinstance(exec_p, Mapping) and "prompt_format" in exec_p` 及 `strict_prior = has_exec_pf or (rec_p.get("prompt_format") == PROMPT_FORMAT)` 判定是否禁止无 `prior_source` 继承，且有 `has_exec_pf` 时 `prior_source` 仅从受信 `exec_p` 读取。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3208）构造无前报 delta 包（`exec` 含 `prompt_format`、无 `prior_source`），保留原受信 `exec` 原始摘要，仅从收据删除 `prompt_format` 并把 `missing` 项改为 `inherited` 指向 rev1，验证直接重放 `verify_document_receipt` 与历史前报重放均拒 `E_REVIEW_RECORD_STALE` 且 `inherited == {}`。
- **R12 P1-2（按 `milestones.PLAN_SCHEMA` 区分草案与确认投影，忽略草案附带的顶层 `requirement_milestone`）**：
  - `review_checks._item_digests`（L1275–L1281）改为以 `is_plan = block.get("schema") == milestones.PLAN_SCHEMA` 区分：草案统一按 `milestones.plan_document` 从 `req_refs` 建归属并读取 `title`；确认投影读 `requirement_milestone` 与 `scope`。
  - `review_checks._slice_spans`（L1575–L1580）使用同一判据 `is_plan = "schema" in top and top["schema"][0] == milestones.PLAN_SCHEMA`，草案附带顶层 `requirement_milestone` 不会切到确认投影口径。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2461）对附带 `requirement_milestone={"REQ-01":"M1"}` 的合法草案断言与 `plan_document` 摘要一致、改 `title` 从 `"A"` 到 `"B"` 必变摘要、且 `"title": "A"` 位于 `in_spans`。
- **R12 P1-3（将草案原始 `req_refs` 数组移出 `_MS_DRAFT_KEYS` 覆盖区间，禁止跨无正文中间版跳过引文核对）**：
  - `review_checks`（L1541、L1575–L1580）拆分 `_MS_DRAFT_KEYS = frozenset({"id", "title", "after", "from_state", "to_state"})` 与 `_MS_PLAN_KEYS = frozenset({"id", "scope", "after", "from_state", "to_state"})`；草案原始 `req_refs` 数组从 `_sub_spans` 中挖空，引用原始数组重复次数/顺序时 `in_slice=False`，不得在 `tinfo is None` 的中间版跳过核对。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2470、L2488–L2511）验证：引用 `to_state`（`"m1_done"`）时 `previous_item_digests` 一致且可继承；引用原始 `req_refs` 数组（`["REQ-01","REQ-01"]`）时 `_in_spans == False`，经无正文确认 rev2（`["REQ-01"]`）到 rev3（`["REQ-01","REQ-01"]`）归 `prior_evidence_unverifiable`、不进 `inherited`。
- **R12 P2-1（ARCH 位置索引在关联匹配前无短路全量验形）**：
  - `review_checks._slice_spans`（L1590）在进入 `for r in ...` 关联匹配前用元组推导无短路校验全部 `components(id, req_refs)`、`modules(id, component)`、`adrs(req_refs, components, modules)`，任一非法元素即置 `bad[0]=True` 并返回 `{}`。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3103）在原反例 ADR 上增加命中的 `"req_refs": ["REQ-01"]` 与非法 `"components": [{}]`，断言 `_text_info` 仍返回空 spans `{}` 且入口拒 `/adrs/0/components` `E_TYPE_MISMATCH`。
- **R12 P2-2（旧 R11 里程碑继承行旧 `item_digest` 兼容路径）**：
  - `review_checks._item_digests(..., legacy_ms=False)`（L1264、L1281）与 `_verify_edge`（L1719）：对 `not has_exec_pf`（旧包 `exec` 不含 `prompt_format`）的里程碑继承边，允许 `src["item_digest"]` 匹配旧未去重草案摘要，同时仍按当前规范口径执行 `_hops_preserve_item` 逐跳内容与引文核验；新包（`has_exec_pf == True`）仍严格要求去重规范摘要。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2512）固定 R11 旧包夹具（rev1/rev2 均含 `["REQ-01","REQ-01"]`、`inherited_from.item_digest` 为旧未去重摘要且与新摘要不同、`exec` 无 `prompt_format`），验证 rev3 回放通过且继承 `REQ-01`；同一旧摘要挂在新 R12 `exec`（含 `prompt_format`）下则拒 `E_REVIEW_RECORD_STALE`。
- **R12 P3（重复 ID 直调 `_milestone_delta_facts` 补齐 `gaps` 与 `blocking` 双诊断断言）**：
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2458–L2460）分别对 `gaps` 与 `blocking` 断言同时包含 `"重复里程碑 id"` 诊断与悬空 `M1`/`M2` 诊断。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run`（16 tests）：exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 tests）：exit 0
- `git diff --check`：exit 0
- 行数：`doc_review.py=398/400`、`review_model.py=616/616`、`milestones.py=934/948`、`review_checks.py=1817/1817`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R12 全部 6 项（3 P1 + 2 P2 + 1 P3）修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
