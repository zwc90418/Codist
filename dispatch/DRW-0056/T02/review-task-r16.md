# DRW-0056 / T02 自评审复审（R16：回应 R15 全部 2 条 P1 + 1 条 P2）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02 对 R15（`dispatch/DRW-0056/T02/astra-r15.md`）全部 **2 条 P1 + 1 条 P2** 的修复是否彻底、无新回归或绕路。

## 本任务写集与边界（请仅评写集，工作区中 0058/0059 改动不在范围）

- 写集：`src/codist/doc_review.py`（398/400）、`src/codist/review_model.py`（616/616）、`src/codist/milestones.py`（934/948，零改动）、`src/codist/review_checks.py`（1817/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`、`src/codist/review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**` 均未改；不新增事件类型。

## R15 全部 3 项修复对照（请逐项源码复核）

- **R15 P1-1（`require_execution=False` 且无 `expected_inherited` 时拒绝仅靠回调授予继承）**：
  - `review_checks.verify_document_receipt`（L1397、L1434）：将 `ex_trusted` 收紧为 `(expected_inherited is not None) or (require_execution and doc_review.is_hex64(trusted_exec_sha256) and ...)`，并将 L1434 `psrc_ok` 改为 `(not require_execution and expected_inherited is not None) or (ex_trusted and ...)`。因此关闭执行重放且未提供宿主 `expected_inherited` 时，即使传入宽松 `verify_inherited_src` 回调，所有 `inherited` 行均在进入 `verified_cov` 前被拒为 `E_REVIEW_RECORD_STALE`。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3391–L3395）沿用自洽伪造 `prior_source` 夹具、传 `require_execution=False` 与宽松回调，同时断言返回 `E_REVIEW_RECORD_STALE` 且 `"REQ-01" not in coverage["req_refs"]`。
- **R15 P1-2（里程碑缺正文中间节点仅有解码确认投影 `PLAN_SCHEMA` 时永不跳过，返回 `prior_evidence_unverifiable`；提供受信快照包时逐跳核验原文）**：
  - `review_checks._evidence_preserved`（L1638–L1640）：在 `tinfo is None` 分支新增 `not (isinstance(_blk, Mapping) and _blk.get("schema") == milestones.PLAN_SCHEMA)` 守卫；里程碑无正文中间版只有解码后的 `PLAN_SCHEMA` 投影，无法证明中间版原文拼写，一律返回 `"unverifiable"`（单调性成立：少提供 rev2 正文证据绝不会把拒绝变成继承）；若调用方通过 `prior_chain[2]` 提供 rev2 受信包快照（`tinfo is not None`），则逐跳在原文字段区间核验引文。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2513–L2532、L2553–L2584）同时验证：
    1) 正向（rev1 `"\u0041"` 引 `\u0041` → 无正文 rev2 `"A"` → rev3 `"\u0041"`）与反向（rev1 `"A"` 引 `"A"` → 无正文 rev2 `"\u0041"` → rev3 `"A"`）均归 `prior_evidence_unverifiable`；
    2) `"m1_done"` 单值引文在不提供 rev2 包时归 `prior_evidence_unverifiable`（`dr_in3_val_nobundle`），在 `prior_chain={2: dr_res2}` 提供 rev2 受信快照后合法继承（`dr_in3_val`）。
- **R15 P2-1（有正文时按单投影字段原始词元查找引文，引文以外的转义不触发误重审）**：
  - `review_checks._slice_spans`（L1575–L1580）：移除里程碑单字段值区间的 `plain` 过滤，保留全部字符串字段值的原始词元区间 `(vs, ve)`（及 `after` 逐元素区间）；有正文时 `_evidence_preserved`（L1644）直接在对应字段原始词元内查找引文，引文外的转义不影响命中；缺正文时由 L1639 守卫兜底。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2585–L2603）覆盖 rev1 `"title":"prefixABC"` 引 `prefix` → rev2 `"title":"prefix\u0041BC"`（有正文），断言 `REQ-01` 合法进入 `inherited` 且不在 `delta_current`。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run`（16 tests）：exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 tests）：exit 0
- `git diff --check`：exit 0
- 行数：`doc_review.py=398/400`、`review_model.py=616/616`、`milestones.py=934/948`、`review_checks.py=1817/1817`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R15 全部 3 项（2 P1 + 1 P2）修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
