# DRW-0056 / T02 自评审复审（R8：回应 R7 全部 5 条 P1 + 5 条 P2 + 1 条 P3）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02 对 R7（`dispatch/DRW-0056/T02/astra-r7.md`）全部 **5 条 P1 + 5 条 P2 + 1 条 P3** 的修复是否彻底、无新回归或绕路。

## 本任务写集与边界（请仅评写集，工作区中 0058/0059 改动不在范围）

- 写集：`src/codist/doc_review.py`（395/400）、`src/codist/review_model.py`（615/616）、`src/codist/milestones.py`（934/948，零改动）、`src/codist/review_checks.py`（1810/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`、`src/codist/review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**` 均未改；不新增事件类型。

## R7 全部 11 项修复对照（请逐项源码复核）

- **R7 P1-1（历史 delta 节点强制核对宿主三类分流；生成端 `split_bad` 不调用执行器）**：
  - `review_checks._verify_prior_node` 强制核对 `rep.get("mode") == ("delta" if any(r < rev for r in prev_revs) else "baseline")`；当 `exp_mode == "delta"` 时，经 `_load_mid_node` 加载直接前驱 `prev_r`，算出相对 `prev_r` 摘要不变且 pin 等价（且无已证实正文引文变化）的项集 `hist_dis_cur`，通过 `disallow_current=hist_dis_cur` 传入 `verify_document_receipt`，既逐行拒收未改项伪称 `current`，又将其排除出 `expected_buckets`/`expected_prompts`。
  - `doc_review.run_document_review` 当 `_validated_inherited` 返回非空 `inh_findings`（含 `split_bad` / 未验前报）时，直接跳过 `_execute_shards` 返回失败结果，不调用外部执行器。
  - 测试：`test_delta_missing_prior_keeps_unchanged_rows_missing` 将 `fc_res` 注册为 rev2 后作为 rev3 前报（带与不带 `prior_chain` 及伪造 `mode="baseline"`）均拒 `E_REVIEW_RECORD_STALE` 且 `inherited == {}`；`test_delta_reverted_item_cannot_skip_registered_predecessor` 断言 `bad_prod`（`split_bad`）调用适配器 0 次。
- **R7 P1-2（正文引文按原始行范围与紧邻上下文逐边核对，杜绝异处同句和中间缺原文兜底 `json.dumps`）**：
  - `review_checks._norm_evidence` 区分机器块内（`_machine_range`）与正文（`in_block=False`），对正文记录精确 `line/end_line` 与紧邻上下文 `_line_ctx(lines, ln, eln)`。
  - `review_checks._evidence_preserved` 对 `in_block=False` 逐边比对同位置 `_line_ctx`，原位置已变即返 `cur_changed`/`mid_changed`（即使文末保留旧句），中间跳缺原文（`txt is None`）即返 `unverifiable`（不再查 `json.dumps(blk)`）；对 `in_block=True` 结合已核等值的项摘要核对机器块区间内引文。
  - 测试：`test_delta_prior_replay_requires_historical_facts` 在 rev2 反转原位置正文且文末追加旧句，断言 `REQ-01` 仍入 `delta_current` 不继承；无正文中间版 rev2 下正文引文返 `prior_evidence_unverifiable`。
- **R7 P1-3（直接前驱历史跨图 pin 不可核时归 `delta_missing` 而非 `delta_current`）**：
  - `review_checks._check_prior_inputs` 记录 `base_pin_unverifiable = base_pin_map is None`；当 `same_item and base_pin_unverifiable` 时直接 `delta_missing[p] = "prior_pins_unverifiable"`，绝不派作 `delta_current`。
  - 测试：`test_delta_middle_hop_changed_slice_only` 构造缺历史目标图事件的 `DRW-0002` rev2（`prior_report=None`），断言 `T01` 为 `delta_missing["prior_pins_unverifiable"]`，即便模型强答全键仍 fail 且不进顶层 `coverage.tasks`。
- **R7 P1-4（里程碑 delta 用候选 `milestones.plan_document(block)` + 候选 PRD pin 算 `to_state` 闭包并按受影响里程碑闭包收敛 `downstream_drawings`）**：
  - 新增 `review_checks._milestone_delta_facts`：基于 `milestones.plan_document(dict(block))` 与候选 `prd` pin 调用 `milestone_to_state`；按候选与前版计划差异及 PRD 单条 REQ 切片差异计算 `target_mids`；再沿 `after` 下游闭包收集 `aff_mids`/`aff_reqs` 过滤 `downstream_drawings`。
  - 测试：`test_delta_confirmed_milestone_round_trip` 注册无关 M1 图纸 `DRW-9999`，验证改 M2 时 `downstream_drawings == ["DRW-0001"]`；新增给 M2 加未覆盖 `REQ-03` 判 `provable=False`（含 `REQ-03` gap）及新增有图纸覆盖的 `M3` 判 `provable=True` 且 `downstream_drawings == ["DRW-0003"]` 两例。
- **R7 P1-5（宿主受信执行事实绑定 `facts_sha256`，防止只改 `downstream_drawings` 绕过重放）**：
  - `doc_review._assemble_bundle` 在 `exec/{sha}.json` 写入 `"facts_sha256": facts_sha`；`review_checks._verify_shard_executions` 核对 `exec_obj["facts_sha256"] == receipt["facts_file"]["sha256"]`；`_facts_valid` 同步核对里程碑 delta 的 `downstream_drawings` 为数组。
  - 测试：`test_delta_confirmed_milestone_round_trip` 仅清空 `facts_file` 中的 `downstream_drawings` 并重绑 `facts_file`+`receipt`，保留原受信 `exec_sha256`，重放拒 `E_REVIEW_RECORD_STALE`。
- **R7 P2-1（里程碑候选入口检查 `artifact_id == MILESTONES` + 无包中间版共用唯一确认事件与 `plan_digest` 校验）**：
  - `review_checks.document_receipt_inputs` 在 `candidate_axes` 后强制要求 `machine["artifact_id"] == review_model.MILESTONES_ID`（拒将合法草案字节交给 `docs/plan.milestones.json`）。
  - 抽取共用 `review_checks._verify_milestone_confirmed`（核 `len(evs) == 1` 与 `plan_digest`），由 `_verify_prior_identity`（直接/带包节点）与 `_load_mid_node`（无包中间版）共同调用。
  - 测试：`test_delta_confirmed_milestone_round_trip` 新增草案字节送 `docs/plan.milestones.json` 拒 `E_REVIEW_RECORD_STALE`，以及无包中间 rev2 有两条重复 `milestones.confirmed` 事件时 rev3 拒继承并报 `E_REVIEW_RECORD_STALE`。
- **R7 P2-2（引文保存稳定材料身份 `("self",)` / `("up", kind, id)`，支持多跳路径变更与上游等价换钉）**：
  - `review_checks._norm_evidence` 将本制品映射为 `("self",)`、上游映射为 `("up", kind, id)`，并在 `_verify_prior_node` 中递归传递；`_evidence_preserved` 逐跳解析到当前节点材料。
  - 测试：`test_delta_prior_replay_requires_historical_facts` 新增三跳路径变更（`drafts/r1/PRD-0001.md` → `drafts/r2/PRD-0001.md` → `prd/PRD-0001.md`）正例；`test_delta_equivalent_repin_with_valid_task_traces` 新增上游引文 `PRD-0001.rev1.json` 经等价换钉 `rev2` 再到 `rev3` 的多跳正例。
- **R7 P2-3（带包/无包中间节点失败上送结构化 stale findings，不吞 `/input/prior/trusted_host`）**：
  - `review_checks._load_mid_node` 与 `node_cache`/`mid_cache` 保留 `(node_or_None, findings)`；`_hops_preserve_item` 将 `mf` 合并到 `out_findings` 并返回 `"stale"`，`_check_prior_inputs` 标记 `prior_evidence_stale` 并使外层返回 `ok=False, code="E_REVIEW_RECORD_STALE"`。
  - 测试：`test_delta_confirmed_milestone_round_trip` 在四代里程碑正例中仅省略 `prior_chain[2]` 的 `author_channel`，断言 `ok=False`、`E_REVIEW_RECORD_STALE`、含 `/input/prior/trusted_host` 且 `REQ-01` 为 `prior_evidence_stale`。
- **R7 P2-4（将集合并集提到推导式外 + 单次核验按 pin 缓存已验证上游材料）**：
  - `review_checks.verify_document_receipt` 在列表推导式外一次计算 `non_cur`；新增 `mat_cache` 供 `_reg_material` 按 `(kind, id, rev)` 缓存已验证上游材料路径、行列表与机器块范围。
- **R7 P2-5（收据记录 `prompt_format: "canonical-json-v2"` 兼容 R7 前旧包）**：
  - `doc_review.PROMPT_FORMAT = "canonical-json-v2"` 写入新收据；`doc_review.build_doc_prompt`/`_rubric_brief`/`_js` 支持 `sort_keys` 参数；`verify_document_receipt` 对缺 `prompt_format` 的旧包按 `sort_keys=False` + 历史 pin 键序重放，对未知版本拒 `E_REVIEW_RECORD_STALE`。
  - 测试：`test_delta_prior_replay_requires_historical_facts` 构造无 `prompt_format`、无 `facts_sha256`、pin 按 `kind,id,rev,hash` 序列化的旧包断言重放通过，并断言未知 `prompt_format` 拒 `E_REVIEW_RECORD_STALE`。
- **R7 P3（补齐省略作者通道两分支的逐项 `delta_missing` 断言）**：
  - `test_delta_rebound_bundle_needs_trusted_execution` 对 `in_no_auth` 和 `in_same_omit` 均补齐 `assertEqual(...["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")`。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run.DocReviewRun.test_delta_coverage_needs_prior_evidence`：exit 0
- `tests.test_doc_review_run.DocReviewRun.test_sharded_receipts_rebuild_coverage_within_size`：exit 0
- `tests.test_doc_review_run`（16 tests）：exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 tests）：exit 0
- `codist.arch check arch/ARCH-0001.md --root .`：`review_checks.py` ratchet 已绿（1810 ≤ 1817），仅余 0058/0059 既知项
- `codist.drawing check drawings/DRW-0056.md --root .`：仅余既知 T03 4 项
- `git diff --check`：exit 0
- 行数：`doc_review.py=395/400`、`review_model.py=615/616`、`milestones.py=934/948`、`review_checks.py=1810/1817`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R7 全部 11 项修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
