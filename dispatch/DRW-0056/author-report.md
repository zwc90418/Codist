# DRW-0056 rev1 图纸起草回执

## 1. 结论

已完成可注册图纸候选 `dispatch/DRW-0056/DRW-0056.rev1.md`（`schema: codist/drawing@7`、`milestone: M10B`、`prd: PRD-0001 rev52`、`arch: ARCH-0001 rev67`、`drawing_hash: 8357e21bd20bfd62e09621946ba639b6aa99b8a332e0bb9b6503d97f82e93b49`）。

- `codist.drawing check dispatch/DRW-0056/DRW-0056.rev1.md --root . --stage list`（exit 2）：**仅剩 `E_PLACEHOLDER_MISSING` 1 条**（由督导在注册前补占位或评审记录），其余零 finding、零 warning。
- `codist.arch check arch/ARCH-0001.md --root .`（exit 0）：无新增红。
- PRD-0001 rev52 的 `REQ-207/208/209` 与 `AC-233/234/235` 共 12 条 case 命令逐字一致；新模块 `review_transport`（io）与 `doc_review`（service）按 `arch.module.provisional` 登记说明，不改 ARCH，`architecture.modules` 仅引用 ARCH rev67 已存在锚点。
- 本班仅新建 2 个文件：`dispatch/DRW-0056/DRW-0056.rev1.md` 与 `dispatch/DRW-0056/author-report.md`，未触碰任何其余文件，未注册、未写账本、未签名。

---

## 2. 三个任务各自覆盖的 REQ / AC / case

| 任务 | kind | REQ / AC | 覆盖的 case 与 `run.id` | 核心职责与写集边界 |
|---|---|---|---|---|
| `T01` | `fix` | `REQ-207` / `AC-233` | `C-01` (`AC-233/c1`, 传输前置)、`C-02` (`AC-233/c2`, 传输前置)、`C-03` (`AC-233/c3`, 传输前置)、`C-04` (`AC-233/c4`, 传输前置) | 从 `src/codist/review_channel.py` 抽取共享只读传输到新 `src/codist/review_transport.py`；新建 `tests/test_doc_review_run.py`；不写 `review.py`。 |
| `T02` | `build` | `REQ-208` / `AC-234` | `C-01` (`AC-234/c1`)、`C-02` (`AC-234/c2`)、`C-03` (`AC-234/c3`)、`C-04` (`AC-234/c4`) | 新建 `src/codist/doc_review.py`；同步共享候选身份与证据输入边界（`review_model.py`、`milestones.py`、`review_checks.py`）与 `tests/test_doc_review_run.py`。 |
| `T03` | `fix` | `REQ-207`、`REQ-209` / `AC-233`、`AC-235` | `C-01` (`AC-233/c1`, 端到端)、`C-02` (`AC-233/c2`, 端到端)、`C-03` (`AC-233/c3`, 端到端)、`C-04` (`AC-233/c4`, 端到端)、`C-05` (`AC-235/c1`)、`C-06` (`AC-235/c2`)、`C-07` (`AC-235/c3`)、`C-08` (`AC-235/c4`) | 接通 `review.py` 正式入口与失败落点、在 `review_checks.py` 按受信时点与对象复核注册证据，并退役旧「只探针」路径；补齐 `tests/test_doc_review_run.py` 全部 12 条用例。 |

---

## 3. 12 条 case 的 `run.cmd` 与 PRD-0001 rev52 原文逐字自查表

对照 `prd/PRD-0001.md`（rev52）机器块 `acceptance` 中 `AC-233/234/235` 的 `verify.cases[]`：

| AC / case | 图纸落点（task / `run.id`） | `run.cmd`（与 PRD 原文逐字比对） | `expect_exit` | 逐字一致 |
|---|---|---|---|---|
| `AC-233/c1` | `T01/C-01`, `T03/C-01` | `{python} -m unittest tests.test_doc_review_run.DocReviewRun.test_four_document_types_execute_then_register` | `0` | 一致 |
| `AC-233/c2` | `T01/C-02`, `T03/C-02` | `{python} -m unittest tests.test_doc_review_run.DocReviewRun.test_probe_only_or_empty_answer_fails` | `0` | 一致 |
| `AC-233/c3` | `T01/C-03`, `T03/C-03` | `{python} -m unittest tests.test_doc_review_run.DocReviewRun.test_fallback_records_actual_exits` | `0` | 一致 |
| `AC-233/c4` | `T01/C-04`, `T03/C-04` | `{python} -m unittest tests.test_doc_review_run.DocReviewRun.test_fallback_exhaustion_fails_without_fake_exit` | `0` | 一致 |
| `AC-234/c1` | `T02/C-01` | `{python} -m unittest tests.test_doc_review_run.DocReviewRun.test_scope_is_local_and_missing_one_ac_fails` | `0` | 一致 |
| `AC-234/c2` | `T02/C-02` | `{python} -m unittest tests.test_doc_review_run.DocReviewRun.test_unknown_duplicate_or_forged_evidence_rejected` | `0` | 一致 |
| `AC-234/c3` | `T02/C-03` | `{python} -m unittest tests.test_doc_review_run.DocReviewRun.test_delta_coverage_needs_prior_evidence` | `0` | 一致 |
| `AC-234/c4` | `T02/C-04` | `{python} -m unittest tests.test_doc_review_run.DocReviewRun.test_sharded_receipts_rebuild_coverage_within_size` | `0` | 一致 |
| `AC-235/c1` | `T03/C-05` | `{python} -m unittest tests.test_doc_review_run.DocReviewRun.test_nonindependent_reviewer_rejected` | `0` | 一致 |
| `AC-235/c2` | `T03/C-06` | `{python} -m unittest tests.test_doc_review_run.DocReviewRun.test_tampered_receipt_rejected` | `0` | 一致 |
| `AC-235/c3` | `T03/C-07` | `{python} -m unittest tests.test_doc_review_run.DocReviewRun.test_effective_point_and_probe_not_execution` | `0` | 一致 |
| `AC-235/c4` | `T03/C-08` | `{python} -m unittest tests.test_doc_review_run.DocReviewRun.test_failed_attempt_does_not_touch_formal_report_path` | `0` | 一致 |

---

## 4. 自证命令与实际输出

工作目录 `F:\codist`，环境变量 `$env:PYTHONPATH='F:\codist\src'`：

### 4.1 `drawing check`

命令：
```powershell
$env:PYTHONPATH='F:\codist\src'
py -X utf8 -m codist.drawing check dispatch/DRW-0056/DRW-0056.rev1.md --root . --stage list
```

退出码：`2`

原样输出：
```text
E_PLACEHOLDER_MISSING /: DRW-0056 rev1 既没有占位（DRW-0056.rev1.placeholder.json）也没有评审记录（DRW-0056.rev1.review.json）：注册前必须落一条
  fix: 写 reviews/<id>.rev<n>.placeholder.json（用 codist.review_placeholder），或补该版本的评审记录
```

结果：仅剩 `E_PLACEHOLDER_MISSING` 1 条（占位由督导在注册前补），其余零 finding、零 warning。

### 4.2 `arch check`

命令：
```powershell
$env:PYTHONPATH='F:\codist\src'
py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .
```

退出码：`0`

原样输出：
```text
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

结果：exit 0，无新增红。

---

## 5. 行数预算来源（实测值 + 锚点）

实测命令（注：Windows PowerShell 5.1 下 `Get-Content` 缺省按本地 ANSI 编码读取，会对含中文注释的 UTF-8 文件误吞换行导致偏少；加 `-Encoding utf8` 后与 `arch_ratchet` 的 Python `Path.read_text(encoding='utf-8').splitlines()` 逐行一致）：

```powershell
foreach ($f in 'src/codist/review.py','src/codist/review_channel.py','src/codist/review_model.py','src/codist/milestones.py','src/codist/review_checks.py') {
  Write-Output "$f : utf8=$((Get-Content -Encoding utf8 $f).Count) (default-GC=$((Get-Content $f).Count))"
}
```

实测结果与 `arch/ratchet.json` 锚点及预算依据（`dispatch/M10/investigation-doc-review.md` 行数预算 + `arch.line_limit=400`）：

| 文件 | UTF-8 实测行数（`Get-Content -Encoding utf8` / `splitlines()`） | `arch/ratchet.json` 锚点 | 本图预算与依据 |
|---|---:|---:|---|
| `src/codist/review.py` | `2090` | `2090` | 全程净增 `≤0`（T01 不写；T03 抽离文档拼装、入口薄分流，不越锚）。 |
| `src/codist/review_channel.py` | `1402` | `1402` | T01 净减 `25–50` 行（目标 `1352–1377`），迁出共享执行循环并保留原 code 包装。 |
| `src/codist/review_model.py` | `616` | `616` | T02 净增 `≤0`，以共享候选身份解析替换里程碑现有分支。 |
| `src/codist/milestones.py` | `948` | `948` | T02 净增 `≤0`，计划确认与文档评审共用候选身份解析。 |
| `src/codist/review_checks.py` | `1817` | `1817` | T02/T03 合计净增 `≤0`，复用既有注册判据边界，不越锚。 |
| `src/codist/review_transport.py`（新建） | — | 无专条（适用 `arch.line_limit=400`） | T01 新建，估算 `70–100` 行，硬顶 `400`。 |
| `src/codist/doc_review.py`（新建） | — | 无专条（适用 `arch.line_limit=400`） | T02 新建，估算 `200–320` 行，硬顶 `400`。 |

---

## 6. 回填与退役计划位置

位于 `dispatch/DRW-0056/DRW-0056.rev1.md` 的 **`## 回填与退役计划（T03）`** 一节（第 23–25 行），并与机器块 `T03` 的 `steps[6]`（`AC-235/c3`）、`must_not`、`done_when.fail` 保持一致：
- T03 落地并按既有流程登记后，由督导固定受信生效点与适用对象；
- `review run --type <非 code>` 退役旧「只探针」生产路径，不再产出可放行报告；
- 探针仅保留诊断，不留可回退至旧放行逻辑的开关；
- 生效点前历史报告与占位不追溯改写，历史 ARCH 纯重钉特例仍按独立 pin 差集判，不得替 PRD 空覆盖开门。

---

## 7. 未动文件确认

- 未改动 `src/**`、`tests/**`、`drawings/**`（含 `drawings/REGISTRY.json`）、`prd/**`、`arch/**`、`ledger/**`、`reviews/**`，以及 `dispatch/**` 下除上述两份交付文件外的任何文件（含 `dispatch/DRW-0056/DRW-0056.candidate.md` 原样保留）。
- 未注册、未写账本、未签名，未运行全量 `unittest discover`。
- `git status --porcelain` 实测结果（本班产出为下述 `dispatch/DRW-0056/DRW-0056.rev1.md` 与 `dispatch/DRW-0056/author-report.md` 两份新增文件；其余条目为工作区既有或并发目录状态，本班均未触碰）：

```text
 M dispatch/M10/status.md
?? dispatch/DRW-0056/DRW-0056.rev1.md
?? dispatch/DRW-0056/author-prompt-rev1.md
?? dispatch/DRW-0056/author-report.md
?? dispatch/DRW-0058/
?? dispatch/DRW-0059/
?? dispatch/M10/investigation-debt-authorization-prompt.md
?? dispatch/M10/investigation-debt-authorization.md
```
