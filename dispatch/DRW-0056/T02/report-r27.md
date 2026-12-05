STATUS: done

# DRW-0056/T02 修复收据（R27：关闭 R26 全部 6 P1 + 2 P2 + 1 P3）

## 1. 结论

已按 `dispatch/DRW-0056/T02/astra-r26.md` 与 `dispatch/M10/approval-s4.md` 关闭 R26 全部 **6 条 P1、2 条 P2、1 条 P3**：

- **写集与行数预算**：仅修改 `src/codist/review_checks.py`（**1917** / ≤1920）、`src/codist/doc_review.py`（**477** / ≤500）、`tests/test_doc_review_run.py`（5448 行）并落盘 `dispatch/DRW-0056/T02/report-r27.md`；未 commit，未改图纸/账本/PRD/ARCH/reviews，未自发评审。
- **验证结果**：`tests.test_doc_review_run` **19/19** 全绿（含 R27 全部新增反例与兼容断言），6 组关联回归 **159/159** 全绿，`git diff --check` 退出码 **0**。

## 2. R26 逐条关闭清单

| 级别与编号 | R26 问题 | 本轮修法与落点 | 测试留痕（`tests/test_doc_review_run.py`） |
|---|---|---|---|
| **P1-1** | 上游依赖少一层（引上游 REQ 未展开关联 AC 与术语原文） | `_hop_objects_status` 新增 `_cmp_prd_pair`：上游 PRD 被引 `("req", rid)` 展开完整 `deps`（REQ + 关联 AC + 涉及术语）逐跳比成员与原始区间；同时在 PRD 等价换钉时对消费方项实际消费的 `req_refs`/`ac_refs` 展开核对。 | `test_delta_equivalent_repin_with_valid_task_traces`（`eroot`：`AC-01.criterion` `A → \u0041` 与 `GTERM.definition` `GDEF → \u0047DEF`，均断言 `T01` 进 `delta_current` 且实派、重放通过） |
| **P1-2** | 任务 pin 类型未校验（`traces.prd.rev=2.0` 与顶层 `2` 字典相等） | 新增 `_valid_prd_pin`（复用 `_explicit_pin_problem` 整数与 64 位 hex 契约）；`_doc_scope_pins` 与 `_slice_spans` 先过 `_valid_prd_pin` 再判等，未通过则拒 `E_REVIEW_RECORD_STALE` 且不登记排除区间 `excl`。 | `test_delta_equivalent_repin_with_valid_task_traces`（`raw_float_pin`：顶层 `2`、T01 `2.0`，断言拒 `/tasks/0/traces/prd` 且 `excl` 不含 `("task","T01")`） |
| **P1-3** | 中间版块与原文取自两份文件；上游展示与归属未复用同快照 | 新增 `_verified_registered_doc` 替代 `_registered_text`，从同一份已验证字节同时生成机器块与 `_text_info`，归档与正本冲突或身份/哈希矛盾记 `stale`、缺归档记 `delta_missing`；`_upstream_material_excerpts` 输出已验快照经 `_replay_upstream_lines` 写入 `ev_vis["snap"]`，`_norm_evidence` 直接复用该快照并校验缓存一致性。 | `test_delta_object_chain_gap_precedes_later_difference`（`aroot`：同哈希不同字节正本/归档冲突判 `stale`、归档错放 rev1 判 `stale` 零派发、删归档落 `prior_evidence_unverifiable`） |
| **P1-4** | 无 `schema` 的旧图纸投影可充当上游原文 | 新增 `_mat_skind` 将来源类型传给 `_text_info`/`_slice_spans`，注册图纸 JSON（含省略 `schema` 的旧件）与里程碑计划 JSON 一律按 `"projection"` 处理并拒绝生成区间；`document_receipt_inputs` 同步拒绝 `.json` 图纸候选。 | `test_delta_drawing_projection_is_not_source`（`lroot`：省略 `schema` 的合法注册 `DRW-0001.rev1.json` 既拒作候选，跨图引用亦落 `prior_evidence_unverifiable` 且不派发） |
| **P1-5** | 缺直接前驱（`baseline_block=None`）误入 `delta_current` 派题 | `_check_prior_inputs` 明确三分：「前版/摘要不可核」→ `delta_missing[prior_evidence_unverifiable]`，「前版已证无此项」或「前后摘要已证不同」→ `delta_current`；`document_receipt_inputs` 在 `b_probs` 失败时清空 `baseline_block`；`doc_review.run_document_review` 在 `ok=False` 且 `pending=[]` 时跳过 `_execute_shards`。 | `test_delta_drawing_projection_is_not_source`（`in_no_base_noprior`：删 rev1 归档且无前报，`delta_current == []`，`T01`/`T02` 均 `prior_evidence_unverifiable`，适配器实收 `[]`） |
| **P1-6** | 历史旧策略 delta 收据按 S4 重定性报 `stale` | `doc_review.DELTA_POLICY = "s4-object-v1"` 写入宿主受信 `exec` 并在 `_verify_shard_executions` 校验；`_verify_prior_node` 按 `exec.delta_policy` 区分旧策略与 S4 历史重放（旧策略允许因窗口变化真实派 `current`），本轮仍由 S4 判继承。 | `test_delta_object_equivalence_is_budget_independent`（`lroot`：固定无 `delta_policy` 的旧 rev2 真实 `current` 收据在 rev3 重放通过并继承 `T01`；带 `delta_policy=s4-object-v1` 的负对照必拒 `stale`） |
| **P2-1** | 缺 `.raw` 与摘要冲突共用 `stale` | `_verify_prior_node` 区分读不到（`OSError`/`KeyError` → 返回 `(None, [])` 标 `missing_snapshot=True`，逐项 `prior_evidence_unverifiable`）与读到字节不符（`_stale` 零派发）；`doc_review._validated_inherited` 对 `missing_snapshot=True` 且无 `inherited` 放行三态分流。 | `test_delta_confirmed_milestone_round_trip`（更新 `in_nosnap` 断言为逐项 `prior_evidence_unverifiable` 不派 `REQ-01`；新增 `in_badsnap` 篡改 `.raw` 断言 `E_REVIEW_RECORD_STALE` 且零派发） |
| **P2-2** | 删计划换预算把已证继承改判成 `missing/shard_plan_budget_mismatch` | `doc_review.run_document_review` 在 `shard_plan` 缺失（`None`）时保留 S4 分流并按新 `max_prompt_bytes` 从权威输入重建分片；仅当传入不匹配的冻结计划时单报 `/input/shard_plan` 错误并零派发，不清空或改写已证 `inherited`。 | `test_delta_object_equivalence_is_budget_independent`（`in2_noplan` 换大预算通过并继承 `T01`；`in2_small` 换大预算拒 `/input/shard_plan`、零派发且 `T01` 仍为 `covered/inherited`） |
| **P3** | 负例回放收据未全部断言（返回值赋给 `_`） | 清除全部 `_run_and_verify_delta` 负例对第三返回值的丢弃，逐一断言 `ver["ok"] is False`、对应 coverage 缺键与预期 finding。 | `test_delta_object_identity_and_raw_bytes`、`test_delta_object_chain_gap_precedes_later_difference`、`test_delta_object_equivalence_is_budget_independent` 及 R27 新增全部负例 |

## 3. 改判与保留对照表（与 `dispatch/M10/approval-s4.md` 一致）

| 类别 | 场景 / 夹具 | S4 现判据 | 状态 |
|---|---|---|---|
| **改判重审** | `prefixABC → prefix\u0041BC`（引文外转义，双向） | `delta_current` / `changed` | 保留未删 |
| **改判重审** | `😀 ↔ \ud83d\ude00`（代理对双向） | `changed` | 保留未删 |
| **改判重审 / 链缺口** | `prior_chain` 数组重数变化 | 直接变化 `delta_current`；三代恢复 `prior_chain_changed_intermediate` | 保留未删 |
| **改判重审** | 宽引文跨字段 / 同对象无关成员变化 / 上游关联 AC 与术语原文转义变化 | `delta_current`（实派） | 保留 + R27 P1-1 补齐 |
| **改判不可核** | `alpha"},` 跨对象逗号、重复键/ID、散文区、无 `schema` 旧图纸投影、缺 `.raw` / 缺直接前驱 | `delta_missing[prior_evidence_unverifiable]`（不派发） | 保留 + R27 P1-4/P1-5/P2-1 补齐 |
| **改判继承** | 仅改分片预算（含删计划换预算重建）或上游选行排名 | `inherited`（不派发） | 保留 + R27 P2-2 补齐 |
| **保留继承** | U+2028 外部位移、对象内连续宽引文、合法等价换钉（含旧策略历史 `current` 收据衔接到本轮 S4） | `inherited` | 保留 + R27 P1-6 兼容 |

## 4. 文件行数与验证收据

| 文件 | 当前行数 | 预算上限 | 判定 |
|---|---:|---:|---|
| `src/codist/review_checks.py` | 1917 | ≤ 1920 | 通过 |
| `src/codist/doc_review.py` | 477 | ≤ 500 | 通过 |
| `tests/test_doc_review_run.py` | 5448 | 测试文件 | 通过 |

| 检查项 | 命令 | 退出码 | 结果 |
|---|---|---:|---|
| 文档评审端到端套件（19 项，含 R27 新增） | `$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run -v` | `0` | `Ran 19 tests in 16.922s — OK` |
| 6 组关联回归套件（159 项） | `$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review` | `0` | `Ran 159 tests in 3.890s — OK` |
| 写集空白/格式检查 | `git diff --check` | `0` | 无输出（0 问题） |
