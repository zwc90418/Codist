# DRW-0056 / T02 自评审复审（R14：回应 R13 全部 3 条 P1 + 3 条 P2）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02 对 R13（`dispatch/DRW-0056/T02/astra-r13.md`）全部 **3 条 P1 + 3 条 P2** 的修复是否彻底、无新回归或绕路。

## 本任务写集与边界（请仅评写集，工作区中 0058/0059 改动不在范围）

- 写集：`src/codist/doc_review.py`（398/400）、`src/codist/review_model.py`（616/616）、`src/codist/milestones.py`（934/948，零改动）、`src/codist/review_checks.py`（1816/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`、`src/codist/review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**` 均未改；不新增事件类型。

## R13 全部 6 项修复对照（请逐项源码复核）

- **R13 P1-1（直接重放 `verify_document_receipt` 与历史入口共用预读 `exec` 并逐行执行受信 `prior_source` 约束）**：
  - `review_checks.verify_document_receipt`（L1397、L1434–L1435、L1447）在 `require_execution=True` 时一次预读 `exec`（并透传给 `_verify_shard_executions(..., preloaded_exec=ex_pre)`），对每条 `inherited` 行先校验 `psrc_ok`：有 `ex_psrc` 时必须三字段（`artifact_rev`/`report_sha256`/`receipt_sha256`）全匹配；无 `ex_psrc` 时仅在非严格旧 `exec`（无 `prompt_format` 且无 `facts_sha256`）且宿主显式提供 `expected_inherited` 时放行，否则一律拒 `E_REVIEW_RECORD_STALE`（即便传入宽松 `verify_inherited_src` 回调或保留 `receipt.prompt_format`）。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3273–L3313）循环验证 `drop_pf in (False, True)` 两种情况，保留原受信 `exec` 摘要与宽松来源回调，直接重放与历史重放均拒 `E_REVIEW_RECORD_STALE`。
- **R13 P1-2（首读 `receipt`/`exec` 失败立即返回 `E_REVIEW_RECORD_STALE` 且整次重放复用同一已验对象；含 `facts_sha256` 的历史 `exec` 亦强制校验格式且无 `prior_source` 不得继承）**：
  - `review_checks._verify_shard_executions`（L1323）要求含 `prompt_format` 或 `facts_sha256` 的 `exec` 必配 `receipt.prompt_format == PROMPT_FORMAT`，封住 R10–R12（`exec` 含 `facts_sha256` 但尚无 `prompt_format`）删除收据格式字段回退旧分支。
  - `review_checks._verify_prior_node`（L1679–L1680、L1716）一次读取 `rec_p` 与 `exec_p/exec_raw` 并即刻核验 `trusted_exec_sha256`，任一首读失败或失配立即返回 `E_REVIEW_RECORD_STALE`；随后通过 `_preloaded=(rec_p, exec_p, exec_raw)` 传给 `verify_document_receipt` 复用同一已验证对象；且 `psrc` 仅从已验 `exec_p` 读取，无 `prior_source` 时 `_verify_edge` 直接返回 `False`、不再回退到旧分支。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3314、L3326）分别覆盖：A) `exec` 含 `facts_sha256` 但无 `prompt_format`/`prior_source`、删 `receipt.prompt_format` → 拒 `E_REVIEW_RECORD_STALE`；B) 传 `prior_artifact_raw` 且 `file_reader` 首读 `receipt`/`exec` 抛 `OSError`、复读成功 → 首读立即拒 `E_REVIEW_RECORD_STALE` 且 `inherited == {}`。
- **R13 P1-3（里程碑位置索引改为按单个投影字段的值区间记录，跨字段/分隔符引文不再跳过无正文中间版）**：
  - `review_checks._slice_spans`（L1575–L1580）将里程碑区间改为按单个投影字段的值区间：`id`/`title`（或确认计划 `scope`）/`from_state`/`to_state` 仅取字段值 `(vs, ve)`，`after` 取数组逐元素的 `(es, ee)`，不再包含键名、冒号、逗号或相邻字段间隔；确认计划同时附 `requirement_milestone` 单项值区间 `(vs, ve)`。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2469–L2477、L2523–L2540）验证：单字段值 `"A"` / `"m1_done"` 落入 `_in_spans` 且跨无正文确认 rev2 合法继承；键名分隔符引文 `'"title": "A"'` 与紧凑 JSON 跨字段引文 `'"id":"M1","title":"scope"'` 均 `_in_spans == False`，端到端三代（rev2 仅确认投影换字段序）归 `prior_evidence_unverifiable`。
- **R13 P2-1（ARCH 区分字段缺失与显式 `null`，并在过滤前核对行对象类型，入口与位置索引口径完全一致）**：
  - `review_checks._slice_spans`（L1550–L1551、L1569、L1587–L1591）改 `sl(d, k)` / `sid(d, k)` 按 `k not in d` 区分缺失与显式 `null`，`arr_of` 拒绝顶层显式 `null`，并在预检前检查 `components`/`modules`/`adrs` 所有行均为 `Mapping`（否则返回 `{}`）。
  - `review_checks.document_receipt_inputs`（L1788）同步校验 `components`/`modules`/`adrs` 非对象行（返回 `/{sec}/{i}` `E_TYPE_MISMATCH`）与显式 `null` 字段。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3167）循环验证命中的 `req_refs=["REQ-01"]` 下 `components=[{}]`、`components=None` 与非对象行 `adrs=[1]` 均使 `_text_info` 返回空 spans `{}` 且入口返回对应路径 `E_TYPE_MISMATCH`。
- **R13 P2-2 & P2-3（精确还原 R11 排序保重摘要公式，并在历史节点按需惰性缓存一次旧摘要）**：
  - `review_checks._item_digests(..., legacy_ms=True)`（L1275–L1281）精确还原 R11 逻辑：优先读取顶层 `requirement_milestone`，否则对 `m["req_refs"]` 排序且保留重复项（`sorted(s_ls(m.get("req_refs")))`），并用 `m.get("scope", m.get("title", ""))`。
  - `review_checks._verify_edge`（L1715）将旧摘要映射惰性缓存在 `anode["legacy_digests"]` 上，同前版多条旧继承行仅计算一次。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2541–L2619）构造乱序重复 `req_refs=["REQ-02","REQ-01","REQ-01"]`、使用独立预计算的固定历史摘要常量 `frozen_r11_ms_dig = "1ea69cda88e0c2d921a024ec9ab0b41af095dbfc6c68d5c3b4ac5549ce847a00"` 写入 rev2 的 `REQ-01`/`REQ-02` 两条旧继承行，断言 rev3 回放通过、双项均继承且 `_item_digests(..., legacy_ms=True)` 仅调用 `1` 次；同一旧摘要挂在新 R12 `exec` 下仍拒 `E_REVIEW_RECORD_STALE`。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run`（16 tests）：exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 tests）：exit 0
- `git diff --check`：exit 0
- 行数：`doc_review.py=398/400`、`review_model.py=616/616`、`milestones.py=934/948`、`review_checks.py=1816/1817`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R13 全部 6 项（3 P1 + 3 P2）修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
