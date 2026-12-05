# 图纸起草合同：DRW-0056 rev1（M10B 文档类评审的执行面，续稿）

本班职责：把已有草稿补成**一张可注册的图纸候选**。你**只**写两个文件：

- `dispatch/DRW-0056/DRW-0056.rev1.md`（图纸候选：散文 + 完整 `codist-drawing` 机器块）
- `dispatch/DRW-0056/author-report.md`（回执）

**其余一律只读**：不改 `src/**`、`tests/**`、`drawings/**`（含 REGISTRY）、`prd/**`、`arch/**`、`ledger/**`、`reviews/**`、`dispatch/**` 下任何其它文件。不注册、不写账本、不签名。

## 0. 先读（全部只读，按顺序）

1. `dispatch/DRW-0056/DRW-0056.candidate.md` —— **已有草稿**（散文三分节已写好：共享传输 / 文档执行与逐项证据 / 入口与退役）。机器块只有骨架：`tasks` 缺 `writes`/`deliverables`/`traces`/`declarations`，`architecture` 缺 `entrypoints`/`wiring`。你的活主要是把机器块补齐。
2. `reqdiscuss/codist/2026-12-01-m10b-doc-review.md` —— 需求来源（#02→REQ-207、#03→REQ-208、#04→REQ-209）。
3. `dispatch/M10/investigation-doc-review.md` —— 独立调查：断点、最小改法、行数预算。
4. `drawings/DRW-0054.md` 与 `drawings/DRW-0057.md` —— **机器块格式模板**。任务键必须与它们一致：`task_id/title/kind/depends_on/prerequisite/steps/deliverables/expected/done_when/must_not/traces/touches/declarations`；`architecture` 里 `arch`、`layers`、`entrypoints`（EP-xx，含 `invoke/auth/limits/resolution_by/e2e`）、`wiring`（W-xx，含 `from/to/e2e/negative/negative_case`）的写法照抄。
5. `prd/PRD-0001.md` 机器块里 `REQ-207/208/209` 与 `AC-233/234/235` 原文（逐字读；判据只能来自它们）。
6. `arch/ARCH-0001.md` 的 `modules` 段与 `arch/ratchet.json`（行数锚点）；`docs/DRAWING-CODES.md`（码表与写集约定）。

## 1. 机器块硬要求

- `schema: "codist/drawing@7"`、`drawing_id: "DRW-0056"`、`revision: 1`、`milestone: "M10B"`、`entry: "T01"`。
- `prd` 钉：`{"id":"PRD-0001","rev":52,"hash":"8b10072bd2171fd01043e8e3a922247ba716b01545ec5fb5bbe186ac0dab97c7"}`。
- `architecture.arch` 钉：`{"arch_id":"ARCH-0001","revision":67,"hash":"9006e740ed1d41a857faa2bce5ce052db52104061e7a653adf8da5de0d106133"}`。
- `scope.req_refs`: `["REQ-207","REQ-208","REQ-209"]`；`scope.ac_refs`: `["AC-233","AC-234","AC-235"]`。
- 任务三个，不许合并、不许加第四个 feature：
  - `T01`（`kind:"fix"`）：从 `review_channel.py` 抽共享只读传输到新 `src/codist/review_transport.py`；`review.py` 净增 ≤0，`review_channel.py` 净减 25–50 行。
  - `T02`（`kind:"build"`）：新建 `src/codist/doc_review.py`（估算 200–320 行，硬顶 400）：按类型送正文/分片、取结构化答卷、宿主本地逐项判 coverage、逐项证据分片、真实退出收据、失败落点。
  - `T03`（`kind:"fix"`）：接线 + 退役旧「只探针」路径；`review.py` 全程净增 ≤0。
- `steps[].run.cmd` **逐字**使用 PRD 里 AC 的 case 命令（12 条，方法名照抄）：
  - AC-233：`test_four_document_types_execute_then_register`、`test_probe_only_or_empty_answer_fails`、`test_fallback_records_actual_exits`、`test_fallback_exhaustion_fails_without_fake_exit`
  - AC-234：`test_scope_is_local_and_missing_one_ac_fails`、`test_unknown_duplicate_or_forged_evidence_rejected`、`test_delta_coverage_needs_prior_evidence`、`test_sharded_receipts_rebuild_coverage_within_size`
  - AC-235：`test_nonindependent_reviewer_rejected`、`test_tampered_receipt_rejected`、`test_effective_point_and_probe_not_execution`、`test_failed_attempt_does_not_touch_formal_report_path`
  - 全部形如 `{python} -m unittest tests.test_doc_review_run.DocReviewRun.<method>`，`expect_exit: 0`，`run.id` 从 `C-01` 连续编号。
- `writes`/`touches`/`deliverables` 精确到文件，至少含：`src/codist/review_transport.py`（新）、`src/codist/doc_review.py`（新）、`src/codist/review.py`、`src/codist/review_channel.py`、`tests/test_doc_review_run.py`（新）。交付物要带 `req_refs` 回指。新模块若未进 ARCH，**不要在图纸里改 ARCH**：在散文里写清用 `arch.module.provisional`（参考 `dispatch/DRW-0049/`），`architecture.modules` 只引用 ARCH 里已存在的锚。
- `forbidden` 写清：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`、`src/codist/supervisor_*.py`、`src/codist/channel_adapter.py`、`src/codist/worker.py`、`src/codist/process_tree.py`。
- 边界（写进 `must_not` 或 step 的 `expect`）：① 不改 code 三栏语义与既有 rubric；② 不改顶层 `exits[]` 的业务出口语义（真实退出进版本化收据）；③ 不手造 `reviewers.json`；④ 不截断大 PRD 冒充全量（超容量确定性分片且验证全部收据）；⑤ 生效点前历史报告不追溯改写；⑥ 失败尝试不占用正式注册报告名。
- 必须有一节**回填与退役计划**：T03 落地并注册后，`review run --type <非 code>` 不再产出「只探针」的可放行结论；探针只作诊断；不留可回退开关。

## 2. 自证（把命令与退出码原样写进回执）

在仓根 `F:\codist` 跑（`$env:PYTHONPATH='F:\codist\src'`）：

1. `py -X utf8 -m codist.drawing check dispatch/DRW-0056/DRW-0056.rev1.md --root . --stage list`
   目标：**只剩一条** `E_PLACEHOLDER_MISSING`（占位由督导在注册前补；其余必须零 finding）。
2. `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → exit 0（不得新增红）。
3. 量行数：`review.py`、`review_channel.py` 的当前实测值（用 `(Get-Content <f>).Count`），并说明预算依据。

**不要**改 `drawings/REGISTRY.json`；**不要**动任何已注册图纸；**不要**跑全量 unittest discover（会挂死）。

## 3. 回执 `dispatch/DRW-0056/author-report.md` 的内容

结论先行 → 三个任务各自覆盖哪几条 AC/case（逐条列）→ 每条 case 的 `run.cmd` 与 PRD 原文一致的自查表 → `drawing check` 与 `arch check` 的实际命令与输出 → 行数预算来源（实测值 + 锚点）→ 退役计划在哪一节 → 明确列出"未动文件"确认（`git status --porcelain` 里只应出现你写的两个文件）。
