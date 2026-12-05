# 图纸候选起草合同：DRW-0056（M10B 文档类评审的执行面）

本班职责：**只起草一张图纸候选** `drawings/DRW-0056.candidate.md`，让它通过 `codist.drawing check`。**不写实现代码、不改任何 src/ 与 tests/ 文件、不注册、不写账本**。图纸注册由督导执行。

## 0. 先读（按顺序，全部只读）

1. `reqdiscuss/codist/2026-12-01-m10b-doc-review.md`——需求来源（#02→`REQ-207`、#03→`REQ-208`、#04→`REQ-209`，`#04` 含失败落点与退役条件）。
2. `dispatch/M10/investigation-doc-review.md`——独立调查：现状断点（`review.py:813/987`）、最小改法与行数预算、`exits` 语义冲突、需求归属。
3. `drawings/DRW-0054.md`——**格式模板**（`codist-drawing` 机器块、tasks/steps/deliverables/expected 写法、ratchet 与写集声明）。
4. `prd/PRD-0001.md` 机器块里的 `REQ-207`、`REQ-208`、`REQ-209` 与 `AC-233`、`AC-234`、`AC-235` 原文（**逐字读，任务判据必须与它们对应，不要自造需求**）。
5. `arch/ARCH-0001.md` 的 `modules` 段与 `arch/ratchet.json`（确认 `review.py` 2090、`review_channel.py` 1402 的锚点，以及现有 module 列表）。

## 1. 图纸内容要求

- `milestone`: `M10B`；`entry`: `T01`。
- `prd` 钉：`PRD-0001` rev **52**、hash `8b10072bd2171fd01043e8e3a922247ba716b01545ec5fb5bbe186ac0dab97c7`。
- `arch` 钉：`ARCH-0001` rev **57**、hash `be0257f77b7767de20e55d6b1bb30f1e66c4d157bb4afaefff85426558f77978`。
- `scope.req_refs`: `REQ-207`、`REQ-208`、`REQ-209`；`scope.ac_refs`: `AC-233`、`AC-234`、`AC-235`。
- 任务拆分按调查 §三 的三块职责，**禁止把三个职责塞进同一个任务**：
  - `T01`（`kind: fix`）：把 `review_channel.py` 里的「选组 / 只读执行 / 回退 / 限量读输出」抽成共享传输，`review.py` 与文档执行都调用它；**`review.py` 净增 ≤0、`review_channel.py` 净减 25–50 行**（调查的预算）。
  - `T02`（`kind: feature`）：新建文档执行模块（调查估算 200–320 行，**不得超过 400 行**否则触发棘轮新条目）：按类型题面送正文、取结构化答卷、宿主本地逐项判 coverage、逐项证据分片、真实退出收据、失败落点与退役开关。
  - `T03`（`kind: fix`）：接线与退役：`review.py` 的文档分支改走 T02、把「只探针」路径降为诊断并在实现落地后退役、补失败语义与独立性复核；**`review.py` 全程净增 ≤0**。
- 每个 task 的 `steps` 用 `c1..cN` 覆盖对应 AC 的 `cases`，`run.cmd` 必须是真实 `unittest` 目标：`{python} -m unittest tests.test_doc_review_run.DocReviewRun.<method>`。AC 的 12 条 case 与测试方法对应如下（**方法名逐字照抄，不要改写**）：
  - `AC-233`：`test_four_document_types_execute_then_register`、`test_probe_only_or_empty_answer_fails`、`test_fallback_records_actual_exits`、`test_fallback_exhaustion_fails_without_fake_exit`
  - `AC-234`：`test_scope_is_local_and_missing_one_ac_fails`、`test_unknown_duplicate_or_forged_evidence_rejected`、`test_delta_coverage_needs_prior_evidence`、`test_sharded_receipts_rebuild_coverage_within_size`
  - `AC-235`：`test_nonindependent_reviewer_rejected`、`test_tampered_receipt_rejected`、`test_effective_point_and_probe_not_execution`、`test_failed_attempt_does_not_touch_formal_report_path`
- `deliverables` / `writes` 精确到文件，至少包含 `src/codist/doc_review.py`（新建）、`src/codist/review.py`、`src/codist/review_channel.py`、`tests/test_doc_review_run.py`（新建）。若新模块要进 ARCH，走 `provisional` 机制（参考 `dispatch/DRW-0049/` 的用法），**不要在图纸里改写 ARCH 正文**。
- 禁写写清：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`、`supervisor_*.py`、`channel_adapter.py`、`worker.py`、`process_tree.py`。
- 边界写进 constraints 或 step 的 expect：① 不改 code 三栏语义与既有 `rubric`；② 不改顶层 `exits[]` 的业务出口语义（真实退出进版本化收据）；③ 不手工创建 `reviewers.json`；④ 不截断大 PRD 冒充全量已审（超容量须确定性分片并验证全部收据）；⑤ 生效点之前的历史报告不追溯改写。
- 图纸里必须有一节写**退役计划**：文档执行落地并注册后，`review run --type <非 code>` 不再产出「只探针」的可放行结论；回填与退役条件与 T03 同一张图。

## 2. 必须自证（把命令与退出码原样写进回执）

1. `py -X utf8 -m codist.drawing check drawings/DRW-0056.candidate.md --root .` → **exit 0**。
2. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → **exit 0**（当前已全绿；不得新增红）。
3. 行数预算：先量 `src/codist/review.py`、`src/codist/review_channel.py` 的实测行数，再读 `arch/ratchet.json` 与 `arch.line_limit` 说明本图为何不新增越线（`review.py` 净增 ≤0、`review_channel.py` 净减）以及新模块为何 ≤400 行。
4. 不得改 `drawings/REGISTRY.json`、不得动任何已注册图纸。

## 3. 回执

`dispatch/M10/drw0056-draft-report.md`：结论先行 → 三个 task 各自覆盖哪几条 AC/case、哪几条明确不做及理由 → `drawing check` 与 `arch check` 的实际命令与退出码 → 行数预算来源（实测值 + 锚点）→ 退役计划在哪一节 → 未动项确认。
