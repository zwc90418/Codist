STATUS: done

# DRW-0056/T02 · R46 修复报告（按 astra-r44f：P1=3 / P2=1）

- 基线 HEAD：`476e15c0`（未做任何 Git 操作，未跑评审；评审由督导另行发起）
- 改动文件：`src/codist/doc_receipt_binding.py`、`src/codist/doc_materials.py`、`src/codist/review_checks.py`、`tests/test_doc_review_run.py`

## 1. 逐条修复对照

### P1-1 前驱缺快照仍能掩盖非法展示行

- **旧行为**：`doc_receipt_binding._check_materials` 只比对 `upstream_lines` 的键集；前驱保留路径键但把行号改为 `[0]`/`[2,1]`/`[]` 或偏离权威派生行并删掉 `.raw` 时，签发器先签发凭据、读 `.raw` 遇缺件后降级为 `missing_snapshot=True` 并进入派发。
- **修法**：
  - `src/codist/doc_receipt_binding.py`：`MaterialEvidence`（61–67 行）增加可选权威展示行 `upstream_lines`；新增 `expected_upstream_lines:114-120` 复用 `doc_materials.upstream_material_excerpts(..., checked=...)` 派生权威行号；新增 `_check_upstream_lines:250-264`（由 `_check_materials:303` 调用），对每个上游路径校验值为**非空严格递增正整数列表且不超过快照总行数**，并在 `evidence.upstream_lines is not None` 时精确比较权威重算行号。
  - `src/codist/review_checks.py`：`_binding_materials:1381-1403`、`_history_materials:1406-1446`、`verify_document_receipt:1471` 在签发前透传可用 scope / `prev_block` 并填充 `MaterialEvidence.upstream_lines`（无法派生 scope 的历史前驱回退到形态与行号上限校验）。
- **新增用例**：`tests.test_doc_review_run.DocReviewRun.test_prior_invalid_upstream_lines_rejected_before_raw`（`tests/test_doc_review_run.py:7182-7237`，覆盖 `[0]`、`[2, 1]`、`[]` 及偏离权威行号四种变体，全部断言零签发、零 `.raw` 读、零派发、`missing_snapshot=False`）。
- **目标 finding 路径**：`/input/doc_receipt/upstream_lines/<material_path>`（本用例为 `/input/doc_receipt/upstream_lines/prd/PRD-0001.rev1.json`；整体键集不匹配仍定位 `/input/doc_receipt/upstream_lines`）。
- **红证据**：`run/r46/10-red-p11.out`（旧实现 4/4 子用例均为 `(1, 1, 1, [], True)`，签发并降级为 `missing_snapshot`）。

### P1-2 证据分片缺路径也能拿到 `.raw` 读取凭据

- **旧行为**：`doc_receipt_binding.check_evidence_shards` 只核分片数量与 `sha256` 总哈希；删除 `evidence_shards[0].path`、改错路径或将 `bytes_len` 改为非整数时签发器仍放行，缺 `.raw` 时被归类为可降级的 `missing_snapshot`。
- **修法**：
  - `src/codist/doc_receipt_binding.py`：新增生产同源命名函数 `evidence_shard_key:36-37` 与 `_valid_artifact_for_key:158-160`；升级 `check_evidence_shards:163-183` 在签发前逐项校验每个分片的 `path`（非空且严格匹配 `evidence_shard_key(artifact, idx + 1, digest)`，无有效 artifact 时以 `json_key_matches` + `shard-{idx+1:03d}.{digest}.json` 兜底）、`sha256`（`is_hex64`）、`bytes_len`（非负非布尔整数），最后再核 `shards_sha256`；`seal_prior_bytes:385` 传入已验 `identity`。
  - `src/codist/review_checks.py`：`_replay_document_receipt:1533` 非执行模式同步传入 `expected_artifact`。
- **新增用例**：`tests.test_doc_review_run.DocReviewRun.test_prior_invalid_evidence_shard_entry_rejected_before_raw`（`tests/test_doc_review_run.py:7239-7293`，覆盖删 `path`、`/other/` 错地址、`shard-002.` 错序号、字符串长度、布尔长度、负长度六种变体，全部断言零签发、零 `.raw` 读、零派发、`missing_snapshot=False`）。
- **目标 finding 路径**：`/input/doc_receipt/evidence_shards/{i}`（本用例为 `/input/doc_receipt/evidence_shards/0`）。
- **红证据**：`run/r46/11-red-p12.out`（旧实现 6/6 子用例均为 `(1, 1, 1, [], True)`）。

### P1-3 带仓库会话的非执行重建仍会外逸 `StoreError`

- **旧行为**：`doc_materials.resolve_cross_drawing_pins` 直接调用 `session.latest_revision("drawing", drawing_id)` 未捕获 `StoreError`；带 `root` + `raw` + `require_execution=False` 调用 `verify_document_receipt` 时经 `_replay_upstream_lines → _scope_and_pins → latest_revision` 绕过 `_binding_materials` 的异常转换，直接外逸 `StoreError`。
- **修法**：
  - `src/codist/doc_materials.py`：将 `resolve_cross_drawing_pins` 迁出并移除未用的 `review_store` 导入（行数 400 → 375）。
  - `src/codist/doc_receipt_binding.py`：承接 `resolve_cross_drawing_pins:123-155`，在共用的跨图取证边界统一捕获 `session.latest_revision` 的 `review_store.StoreError`，转为 `E_REVIEW_RECORD_STALE` finding 并保留 `exc.path` 与 `exc.detail`。
  - `src/codist/review_checks.py`：`_scope_and_pins:907` 改调 `resolve_cross_drawing_pins`；`_binding_materials:1381-1391` 删除重复的 `except review_store.StoreError`，改为若 `_scope_and_pins` 产生 `problems` 直接返回 `MaterialEvidence(None, {}, problems[0]["message"], problems[0]["path"])`；`_replay_upstream_lines:1366-1368` 对 `up_probs` 中的 `E_REVIEW_RECORD_STALE` 直接透传至 `findings` 并提前返回。
- **新增用例**：`tests.test_doc_review_run.DocReviewRun.test_replay_unreadable_cross_drawing_registry_both_modes`（`tests/test_doc_review_run.py:7295-7315`，同一损坏 `drawings/REGISTRY.json` 分别走 `require_execution=True` 与 `require_execution=False`，断言均不抛异常、稳定返回 `E_REVIEW_RECORD_STALE` + 同一路径 `["/registry"]` + 含 `REGISTRY.json`）。
- **目标 finding 路径**：`/registry`（与 `StoreError.path` 一致）。
- **红证据**：`run/r46/12-red-p13.out`（旧实现非执行模式抛出未捕获 `StoreError`）。

### P2-1 主报告可声明与受信执行记录矛盾的尝试次数

- **旧行为**：`doc_review._assemble_bundle:260` 写入 `attempt_count = len(ctx["exits"])`，但签发器未核对 `report.input.doc_receipt.attempt_count` 与 `len(ex["exits"])`，篡改为 `0` 重放仍返回 `ok=True`。
- **修法**：
  - `src/codist/doc_receipt_binding.py`：`seal_prior_bytes:376-377` 在 `_answer_manifest` 核验 `exits` 之后，以非布尔整数校验 `is_int(ref.get("attempt_count")) and ref["attempt_count"] == len(ex["exits"])`，不符即拒 `Rejected("/input/doc_receipt/attempt_count", ...)`。
- **新增用例**：`tests.test_doc_review_run.DocReviewRun.test_replay_rejects_mismatched_attempt_count`（`tests/test_doc_review_run.py:7317-7350`，覆盖 `0`、`True`、缺失三种变体，断言 `E_REVIEW_RECORD_STALE`、`["/input/doc_receipt/attempt_count"]` 及零签发、零 `.raw` 读）。
- **目标 finding 路径**：`/input/doc_receipt/attempt_count`。
- **红证据**：`run/r46/13-red-p2.out`（旧实现 3/3 子用例均返回 `ok=True`）。

## 2. 八文件行数预算（C-6）

| 文件 | 变更前 | 变更后 | Δ | 硬顶 | 状态 |
|---|---:|---:|---:|---:|---|
| `src/codist/doc_receipt_binding.py` | 307 | 392 | +85 | 400 | PASS（余 8 行，0 分号，无单行多语句） |
| `src/codist/review_checks.py` | 1804 | 1814 | +10 | 1817 | PASS（余 3 行） |
| `src/codist/doc_materials.py` | 400 | 375 | -25 | 400 | PASS（迁出跨图解析至 `doc_receipt_binding`） |
| `src/codist/doc_review.py` | 400 | 400 | 0 | 400 | PASS（未改动） |
| `src/codist/doc_delta.py` | 369 | 369 | 0 | 400 | PASS（未改动） |
| `src/codist/doc_snapshot.py` | 370 | 370 | 0 | 400 | PASS（未改动） |
| `src/codist/doc_facts.py` | 391 | 391 | 0 | 400 | PASS（未改动） |
| `tests/test_doc_review_run.py` | 7160 | 7354 | +194 | 无硬顶 | PASS（新增 4 个测试方法） |

## 3. 验收与红证据表

| 编号 | 阶段 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---:|---|---|
| RED-P11 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_prior_invalid_upstream_lines_rejected_before_raw` | 1 | `run/r46/10-red-p11.out` | `5d0f8bcade96324972fbb7ca869848622b036dca6efcf39252ebdf42a0383765` |
| RED-P12 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_prior_invalid_evidence_shard_entry_rejected_before_raw` | 1 | `run/r46/11-red-p12.out` | `6fc0c531f44fa62e85812187fba2807fac868fc9c888ed8f6273f568c42c0e4d` |
| RED-P13 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_replay_unreadable_cross_drawing_registry_both_modes` | 1 | `run/r46/12-red-p13.out` | `5fc6ef23f9abe42d1a80a9b696065f6aeeaae4ff4b2dc784c0d812f1eb2fe569` |
| RED-P2 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_replay_rejects_mismatched_attempt_count` | 1 | `run/r46/13-red-p2.out` | `4292feb356e98c1bdad347952c000cbd28db319722eecec0b52c4fd1e8be989c` |
| C-1 | green | `python -X utf8 -m unittest tests.test_doc_review_run` | 0 | `run/r46/01-doc.out` | `1624dac9bea55145a8454f60c92261b5cdbcac870eb0359b671162bb0d2825bf` |
| C-2 | green | `python -X utf8 -m unittest tests.test_m6_review` | 0 | `run/r46/02-m6.out` | `c76c0296c24b0dc465f1348b64a67f9775732c79705834812d74e9b5157c786e` |
| C-3 | green | `python -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 0 | `run/r46/03-regression.out` | `197bc65e06fa73cdef2bba36ad19a52a67e3aa7c4b5ab70d9f360450a55c6d10` |
| C-4 | green | `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` | 0 | `run/r46/04-arch.out` | `8ce7dc66427ecd0e35c145d2ca6471311fd17d58fa3472bb32c85212af3f9837` |
| C-5 | green | `git diff --check -- src/codist tests` | 0 | `run/r46/05-diff-check.out` | `01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b` |
| C-6 | green | 八文件行数统计 | 0 | `run/r46/06-budgets.out` | `c3f9e45ec3b6d610411e205b3eea19b317b385778854f45dc8b8bb1fbc540740` |

### C-1 … C-6 尾部输出

- **C-1 (`run/r46/01-doc.out`)**：
  ```text
  ----------------------------------------------------------------------
  Ran 47 tests in 20.885s

  OK
  ```
- **C-2 (`run/r46/02-m6.out`)**：
  ```text
  ----------------------------------------------------------------------
  Ran 66 tests in 2.403s

  OK
  ```
- **C-3 (`run/r46/03-regression.out`)**：
  ```text
  Ran 93 tests in 1.894s

  OK
  ```
- **C-4 (`run/r46/04-arch.out`)**：
  ```text
  arch.line_limit: 400
  W_ARCH_PLANNED_MATERIALIZED /modules: src/codist/doc_receipt_binding.py 已落盘但 ARCH 仍标 planned（施工期告警；转正前禁止 arch register 与收口）
    fix: 已登记 planned 且在 target_state 的源码文件已在施工期落盘；仅 arch check CLI 告警放行，转正为 existing 前禁止 arch register 与收口
  W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
  ```
- **C-5 (`run/r46/05-diff-check.out`)**：空输出，退出码 0。
- **C-6 (`run/r46/06-budgets.out`)**：
  ```text
  src/codist/doc_receipt_binding.py: 392
  src/codist/review_checks.py: 1814
  src/codist/doc_materials.py: 375
  src/codist/doc_review.py: 400
  src/codist/doc_delta.py: 369
  src/codist/doc_snapshot.py: 370
  src/codist/doc_facts.py: 391
  tests/test_doc_review_run.py: 7354
  ```

## 4. 未做清单与纪律确认

- **未做第 3 步（材料派生去重）**：留待下一轮 R45，本轮未做 `_binding_materials` / `_replay_upstream_lines` / `document_receipt_inputs` 的材料派生去重重构。
- **未跑评审**：未启动任何评审通道，待督导另行发起 `gpt-6.2-astra` 复审。
- **未碰禁止写集与非目标文件**：未触碰 `ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/**`、`reviews/**`、`dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`；未改动任何既有测试断言。
- **未做 Git 操作**：未执行 `git add` / `git commit` / `arch register`。
