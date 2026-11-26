# 自评审提示词（REVIEW-BASIS r1）

你是独立只读代码评审者（不要修改文件，也不要运行测试套件）。

## 审查背景与任务要求

本轮修复代码评审报告（`codist.review run --type code --task <DRW>/<Tx>`）无法通过 `review_schema.check_release_basis` 的两个根因：
1. `src/codist/review.py` 原先将顶层 `coverage` 恒写空、`reviewer.independence_declared` 恒写 `False`、`brief` 恒写「coverage 为空、未声明独立性，本报告不作为放行依据」。
2. 要求：
   - 顶层 `coverage` 从三栏 lens 的 `coverage` 段汇总（`req_refs`/`ac_refs` 去重稳定排序，`tasks` 至少包含被评 `task_id`，`anchors` 从图纸 `traces` 回指 PRD `source_refs`，取不到留空但不清空其余三面）；
   - `independence_declared` 仅当通道只读证明（`declared`/`argv`）、`role=reviewer` 且评审通道 `(provider, model)` 与该任务 worker 通道不同时才为 `True`，任一条件不满足保持 `False` 并在 `brief` 说明缺哪一条；
   - `brief` 按实际汇总结果陈述且不超 `MAX_BRIEF_CHARS`（600）；
   - 不放宽 `check_release_basis` 任何条件；
   - `src/codist/review.py` ≤ 2102 行（当前 2099）、`src/codist/review_schema.py` ≤ 976 行（当前 930）、`src/codist/review_report.py` ≤ 400 行（当前 399）、`src/codist/review_inputs.py` ≤ 400 行（当前 91）；
   - `tests/test_review*.py` 既有断言一字未改；不改禁改目录。

## 本轮改动文件

1. `src/codist/review.py`（仅在 `run()` / `_run_report()` 传 `events` 并把原 3 处写死值替换为调用 `review_schema` 与 `review_inputs`）
2. `src/codist/review_schema.py`（收紧既有格式注释腾出行数不改既有逻辑；新增 `coverage_from_lenses`、`worker_channel_from_context`、`independence_from_proof`、`run_brief`）
3. `src/codist/review_inputs.py`（io 层新增 `trace_anchors` 从图纸 `traces` 解析 PRD `source_refs`）
4. `src/codist/review_report.py`（修复 `latest_completed_round` 原来假定 `review run` 产出必为 `independence_declared=False` 的判断，改为核对 `origin` 绑定是否与 `binding` 一致）
5. `tests/test_review_schema.py`（新建离线单测 + 端到端集成测试）
6. `tests/test_submit_review_report.py`（仅第 59 行：因 `coverage` 已按要求汇总非空，`submit.accept_code` 对未声明独立性报告的首个拒绝码由 `E_FIELD_MISSING` 变为 `E_CAPABILITY`）

## 已跑证据摘要

- C-01（`DRW-0027/T01` 真实 `RELEASE-PROBE`）：`run_exit=0`、`check_exit=0`（`records=ok`），`coverage` 4/4 面完整（`anchors=["codist/2026-11-24-m8c-convergence#01"]`, `req_refs=["REQ-170"]`, `ac_refs=["AC-196/c1","AC-196/c2","AC-196/c3"]`, `tasks=["DRW-0027/T01"]`），`independence_declared=true`，带 `--at` 时 `check_release_basis == []`。
- C-02：`test_review_schema` + `test_review_channel` + `test_review_debt` 61 tests OK。
- C-03：`test_worker_entry` + `test_code_capability_trace` + `test_capability_claim_binding` 49 tests OK。
- Targeted：`test_review_lenses` + `test_review_report` + `test_submit_review_report` + `test_code_bundle` + `test_supervisor_wake` + `test_review_model` + `test_review_record_gate` 106 tests OK。
- C-04：`dispatch/M9/gates.py --milestone M8 --no-suite` 13 门全绿 `ALL GREEN`（含 `05-arch`）。

## 评审要求

请直接用只读命令查看 `git diff` 与相关源文件，按以下三个维度严格审查（严禁运行测试套件）：
1. **正确性与边界（biz）**：`coverage_from_lenses`、`trace_anchors`、`worker_channel_from_context`、`independence_from_proof`、`run_brief` 以及 `latest_completed_round` 是否存在逻辑漏洞、假阳性（误判独立性为 True）、路径安全问题、或者违反需求判据？
2. **破坏面与回归（break）**：是否改坏了既有契约、序列化稳定性、或 `review_schema.py` 压缩格式时意外改动了任何既有错误码/消息/行为？`review_report.py` 的改动是否会放过损坏报告或误拒合法签字副本？
3. **架构纪律（arch，R1–R22 + M1）**：层边界（domain/io/service/cli）、棘轮行数、确定性、fail-closed。

请按如下格式输出评审结论：
- 列出每条 finding，注明级别（`P0` / `P1` / `P2` / `P3`）、文件与行号、问题根因与可执行修复建议；
- 末尾给出汇总：`SUMMARY: P0=<n> P1=<n> P2=<n> P3=<n> VERDICT=<pass|pass-with-notes|fail>`。
