# DRW-0056 / T02 自评审复审（R15：回应 R14 全部 2 条 P1 + 1 条 P2 + 1 条 P3）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02 对 R14（`dispatch/DRW-0056/T02/astra-r14.md`）全部 **2 条 P1 + 1 条 P2 + 1 条 P3** 的修复是否彻底、无新回归或绕路。

## 本任务写集与边界（请仅评写集，工作区中 0058/0059 改动不在范围）

- 写集：`src/codist/doc_review.py`（398/400）、`src/codist/review_model.py`（616/616）、`src/codist/milestones.py`（934/948，零改动）、`src/codist/review_checks.py`（1817/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`、`src/codist/review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**` 均未改；不新增事件类型。

## R14 全部 4 项修复对照（请逐项源码复核）

- **R14 P1-1（直接重放在无 `expected_inherited`、仅靠回调授予继承时强制校验 `trusted_exec_sha256`；公开入口移除 `_preloaded`，始终从已验原始字节解析）**：
  - `review_checks.verify_document_receipt`（L1388、L1394、L1397、L1434）：移除 `_preloaded` 参数，始终从 `file_reader` 的已验字节解析 `receipt` 与 `exec`；新增 `ex_trusted = (not require_execution) or (expected_inherited is not None) or (doc_review.is_hex64(trusted_exec_sha256) and ref.get("exec_sha256") == trusted_exec_sha256 and ex_raw is not None and sha256_hex(ex_raw) == trusted_exec_sha256)` 并在 L1434 要求 `psrc_ok` 必先满足 `ex_trusted`。
  - `review_checks._verify_prior_node`（L1679–L1680、L1717）：首读并校验 `rec_raw`/`exec_raw` 后，通过仅缓存已验原始字节的包装 `file_reader` 传给 `verify_document_receipt`，保证整次重放只读一次且对象一律从已验字节解析。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3340–L3354）构造 `exec`、`receipt`、分片三处全部自洽伪造同一 `prior_source` 的无前报 delta 包，不传 `expected_inherited` 与 `trusted_exec_sha256`、仅传宽松 `verify_inherited_src=lambda _p, _s: True` 调用 `verify_document_receipt` → 断言拒 `E_REVIEW_RECORD_STALE`。
- **R14 P1-2（里程碑单字段值区间排除含转义拼写的 JSON 字符串词元）**：
  - `review_checks._slice_spans`（L1575–L1580）：在里程碑分支定义 `plain = lambda fv, s, e: isinstance(fv, str) and "\\" not in fv and raw_json[s:e] == f'"{fv}"'`，仅当原始 JSON 字符串词元与无反斜杠规范明文字面量 `f'"{fv}"'` 完全相等时才计入投影字段区间（`title`/`scope`/`id`/`from_state`/`to_state`、`after` 逐元素与确认计划 `requirement_milestone` 值均同口径）；`"\u0041"` 等转义拼写一律 `in_slice=False`，遇缺正文节点归 `prior_evidence_unverifiable`。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2543–L2566）构造 rev1 `"title":"\u0041"` 引 `\u0041` → rev2 `"title":"A"`（仅确认投影）→ rev3 恢复 `"\u0041"`，验证 `_in_spans == False` 且端到端归 `prior_evidence_unverifiable`；同时保留 `"m1_done"` 单值跨缺正文 rev2 合法继承正例（L2522）。
- **R14 P2-1（恢复 `exp_mode` 独立赋值，修复缺 `prior_file_reader` 时的 `UnboundLocalError`）**：
  - `review_checks._verify_prior_node`（L1678–L1679）：将 `exp_mode` 恢复为独立先行赋值，避免 `not callable(reader)` 短路时报错消息读取未绑定变量。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3388–L3392）从公开入口 `document_receipt_inputs` 传入身份匹配前报、受信摘要与作者通道但省略 `prior_file_reader=None`，断言返回 `E_REVIEW_RECORD_STALE` 且 `inherited == {}`（不抛异常）。
- **R14 P3-1（解除 P1-2 两个回归断言的代偿条件）**：
  - 格式校验（L3355–L3374）：使用原本通过且无任何继承行的基线包 `is_res1`（将 `exec` 去掉 `prompt_format` 保留 `facts_sha256`），先断言保留 `receipt.prompt_format` 时 `verify_document_receipt` 通过，再仅删 `receipt.prompt_format` 断言拒 `E_REVIEW_RECORD_STALE`。
  - 首读失败（L3375–L3387）：循环分别让 `receipt` 或 `exec` 单独首读抛 `OSError`（复读成功），断言两种情况均返回 `E_REVIEW_RECORD_STALE`、`inherited == {}` 且失败目标路径的读取计数严格等于 `1`。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run`（16 tests）：exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 tests）：exit 0
- `git diff --check`：exit 0
- 行数：`doc_review.py=398/400`、`review_model.py=616/616`、`milestones.py=934/948`、`review_checks.py=1817/1817`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R14 全部 4 项（2 P1 + 1 P2 + 1 P3）修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
