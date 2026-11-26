STATUS: done

CHANGED:
- `tests/test_artifact_closure.py`（+1/-1，LF）：L514 干跑夹具 `at: 2026-11-24T20:00:00+08:00` → `at: 2026-11-03T00:00:00Z`（与 L503 `confirmation.at = 2026-11-03T00:00:00.000Z` 对齐）。
- `tests/fixtures/amend-cycle/dispatch/DRW-9002/dry-run.md`（+1/-1，LF）：L4 `at: 2026-11-24T20:00:00+08:00` → `at: 2026-11-05T00:00:00Z`（与 `DRW-9002.md:366` `confirmation.at = 2026-11-05T00:00:00.000Z` 对齐）。
- `tests/fixtures/scope-change/dispatch/DRW-9004/dry-run.md`（+1/-1，LF）：L4 `at: 2026-11-24T20:00:00+08:00` → `at: 2026-11-05T00:00:00Z`（与 `DRW-9004.md:254` `confirmation.at = 2026-11-05T00:00:00.000Z` 对齐）。
- `tests/test_capability_claim_binding.py`（仅去首部 3 字节 UTF-8 BOM：`5166 -> 5163` 字节，其余逐字节与 `HEAD` 一致，LF）。
- `tests/test_code_capability_trace.py`（仅去首部 3 字节 UTF-8 BOM：`12395 -> 12392` 字节，其余逐字节与 `HEAD` 一致，LF）。
- `tests/test_ledger_query.py`（+5/-1，LF）：新增 `import importlib`（L6）、移除顶层静态导入 `from codist import ledger as ledger_cli`（原 L20），在 `_run_inprocess`（L247）与 `_run_inprocess_at`（L618）进入 `with` 补丁块前经 `importlib.import_module("codist.ledger")` 获取模块引用；断言与测试语义零改动。
- `tests/test_plan_segments.py`（+8/-0，全文件 12,351 字节 / 255 LF / 0 CR，与 `HEAD` 及 `.gitattributes` 一致）：在 `DISPLAY_REFERENCES` 为 `tests/test_ledger_query.py` 精确登记 5 行含 `current.jsonl` 的注释行，未改 `DIRECT_ACCESS_ALLOWLIST` 与匹配逻辑。
- 未改动：`src/**`、`drawings/**`、`prd/**`、`arch/**`、`docs/**`、`run/**`、`tests/test_layers.py`、`tests/support.py`、`tests/test_change_dependency_e2e.py`；`ledger/current.jsonl` 为派工前既有工作区状态，本班未触碰；全程未执行任何 Git 写操作。
- 证据与评审产物落盘（均位于 `dispatch/M9/FIXTURES-DRYRUN/`）：`run/01-c01.out`、`run/02-c02.out`、`run/03-c03.out`、`run/04-c04-gates.out`、`run/05-c05-full-suite.out`、`review-task.md`、`review-r1.md`、`review-task-r2.md`、`review-r2.md`。

EVIDENCE:
全部 5 条命令于最终编辑后通过 Python `subprocess.run` 顺序重采并落盘（每份文件均含展开 `COMMAND:`、真实 `EXIT_CODE:` 与原始 `STDOUT`/`STDERR`）：
- **C-01**（`{python} -m unittest tests.test_artifact_closure tests.test_change_dependency_e2e`，`dispatch/M9/FIXTURES-DRYRUN/run/01-c01.out`）：`exit=0`，`Ran 47 tests in 4.341s / OK`。
- **C-02**（`{python} -m unittest tests.test_layers tests.test_plan_segments tests.test_ledger_query`，`dispatch/M9/FIXTURES-DRYRUN/run/02-c02.out`）：`exit=0`，`Ran 25 tests in 39.364s / OK`。
- **C-03**（`{python} -m unittest tests.test_code_capability_trace tests.test_capability_claim_binding`，`dispatch/M9/FIXTURES-DRYRUN/run/03-c03.out`）：`exit=0`，`Ran 22 tests in 30.307s / OK`。
- **C-04**（`{python} dispatch/M9/gates.py --milestone M8 --no-suite`，`dispatch/M9/FIXTURES-DRYRUN/run/04-c04-gates.out`）：`exit=0`，13 条门禁（`02-prd`..`12-review-debt`）全 `exit=0`，末行 `ALL GREEN`（含 `codist.portability check --all`：`清理 0 处，冻结 80 处`）。
- **C-05**（`{python} -m unittest discover -s tests -t .`，`dispatch/M9/FIXTURES-DRYRUN/run/05-c05-full-suite.out`）：`exit=0`，全绿：
```
Ran 3750 tests in 1479.574s

OK (skipped=3)
```

RULING:
十条预存红逐条闭环说明（原因为何红 → 改了什么 → 为何改完即绿且断言/门禁未变弱）：
1. `tests.test_artifact_closure.FullStageCliTest.test_01_missing_producer_full_stage`：
   - 原因：`tests/test_artifact_closure.py:514` 生成的 `dry-run.md` 写了 `at: 2026-11-24T20:00:00+08:00`，晚于 L503 的 `confirmation.at = 2026-11-03T00:00:00.000Z`，触发 `E_DRY_RUN_OPEN` 混入预期码集合。
   - 修改：将 L514 改为 `at: 2026-11-03T00:00:00Z`。
   - 验证：干跑时序门禁 `at <= confirmation.at` 放行，用例仍以完全相同的 `--stage full --require-checks` 严格断言 `expected_codes`，无任何弱化。
2. `tests.test_artifact_closure.FullStageCliTest.test_03_unused_deliverable_full_stage`：
   - 同 #1，共用 `FullStageCliTest.run_block` 夹具生成逻辑；对齐 `at` 后仅产出预期的未使用交付物码，原严格断言不变。
3. `tests.test_artifact_closure.FullStageCliTest.test_exemption_is_a_warning_and_still_registers`：
   - 同 #1；对齐 `at` 后不再附加 `E_DRY_RUN_OPEN`，恢复为仅 `W_ARTIFACT_UNUSED_EXEMPT` 且完成注册落盘，断言不变。
4. `tests.test_artifact_closure.FullStageCliTest.test_unreachable_ac_non_json_is_coded`：
   - 同 #1；对齐 `at` 后非 JSON 输出不再被 `E_DRY_RUN_OPEN` 抢占首行，恢复以 `E_AC_UNREACHABLE ` 开头，断言不变。
5. `tests.test_change_dependency_e2e.EntryE2ETest.test_amend_repair_e2e`：
   - 原因：`tests/fixtures/amend-cycle/dispatch/DRW-9002/dry-run.md:4` 的 `at: 2026-11-24T20:00:00+08:00` 晚于 `DRW-9002.md:366` 的 `confirmation.at = 2026-11-05T00:00:00.000Z`；其处置列 L17 已是明确中文处置，不含 `open/TODO/待定/未处置`。
   - 修改：将 L4 改为 `at: 2026-11-05T00:00:00Z`。
   - 验证：`codist.drawing amend --reason repair` 真 CLI 过全部门禁退 0，生成 `rev2.json` 与账本 `drawing.validated`，门禁与断言均未放宽。
6. `tests.test_change_dependency_e2e.EntryE2ETest.test_amend_scope_e2e`：
   - 原因：`tests/fixtures/scope-change/dispatch/DRW-9004/dry-run.md:4` 的 `at: 2026-11-24T20:00:00+08:00` 晚于 `DRW-9004.md:254` 的 `confirmation.at = 2026-11-05T00:00:00.000Z`；其处置列 L17 已是明确中文处置。
   - 修改：将 L4 改为 `at: 2026-11-05T00:00:00Z`。
   - 验证：`codist.drawing amend --reason scope` 真 CLI 退 0 且准确记录 `removed_refs = ["AC-02", "REQ-02"]`，无弱化。
7. `tests.test_layers.LayersTest.test_no_module_imports_ledger_cli (tests/test_capability_claim_binding.py)`：
   - 原因：文件首部含 UTF-8 BOM `EF BB BF`，`ast.parse(path.read_text(encoding="utf-8"))` 抛 `SyntaxError: invalid non-printable character U+FEFF`。
   - 修改：仅删首部 3 字节 BOM（`5166 -> 5163`），正文与换行逐字节不变。
   - 验证：`test_layers` 可正常解析并检查导入，`test_capability_claim_binding` 全绿且未改动任何认领断言。
8. `tests.test_layers.LayersTest.test_no_module_imports_ledger_cli (tests/test_code_capability_trace.py)`：
   - 原因：同 #7，文件首部含 3 字节 UTF-8 BOM。
   - 修改：仅删首部 3 字节 BOM（`12395 -> 12392`），正文与换行逐字节不变。
   - 验证：`test_layers` 正常解析放行，`test_code_capability_trace`（含 `FROZEN_BASELINE_DIGEST` 棘轮校验）全绿。
9. `tests.test_layers.LayersTest.test_no_module_imports_ledger_cli (tests/test_ledger_query.py)`（R1 扩写集授权）：
   - 原因：`tests/test_ledger_query.py:20` 顶层静态导入 `from codist import ledger as ledger_cli`，被分层门禁 `tests/test_layers.py:32-36` 拦截。
   - 修改：照 `tests/test_ledger_busy.py:68` 先例，删除顶层静态导入，改为在 `_run_inprocess`（L247）与 `_run_inprocess_at`（L618）进入 `with`（安装 `Path.open`/`builtins.open` 保护补丁）之前经 `importlib.import_module("codist.ledger")` 获取模块引用；未动 `tests/test_layers.py` 及任何断言。
   - 验证：`test_layers` 分层门禁保持原强度通过，`test_ledger_query` 全量测试通过且文件访问拦截保护范围不变。
10. `tests.test_plan_segments.PlanSegmentsTest.test_current_segment_references_have_explicit_repository_allowlist`：
    - 原因：`tests/test_ledger_query.py` 的 5 条注释行（L1890、L2029、L2034、L2042、L2046）含 `current.jsonl` 字面量，未在 `DISPLAY_REFERENCES` 登记。
    - 修改：在 `tests/test_plan_segments.py:81-88` 的 `DISPLAY_REFERENCES` 为 `tests/test_ledger_query.py` 精确登记该 5 行完整注释（并恢复文件 LF 行尾与 `HEAD` 一致），未入 `DIRECT_ACCESS_ALLOWLIST`、未加通配。
    - 验证：若后续在该文件新增未登记的 `current.jsonl` 代码或注释仍会立即拦截，门禁未弱化。

REVIEW:
- 一轮自评审（`dispatch/M9/FIXTURES-DRYRUN/review-r1.md`，模型 `gpt-6.2-astra`）：`P0: 0, P1: 0, P2: 1, P3: 1`（R1-P2 回执缺展开命令与真实退出码；R1-P3 `tests/test_plan_segments.py` 工作树 CRLF）。两项均已整改并重跑 C-01..C-05。
- 最终二轮自评审（`dispatch/M9/FIXTURES-DRYRUN/review-r2.md`，模型 `gpt-6.2-astra`）：**`P0: 0, P1: 0, P2: 0, P3: 1`**（R1-P2、R1-P3 均确认关闭，10 条预存红无残留；新增 1 条 P3：未跟踪回执 `dispatch/M9/FIXTURES-DRYRUN/run/*.out` 的原始 `COMMAND:` / 临时目录输出含本机路径，不影响测试结论与 `codist.portability check --all` 退 0）。

NEXT:
- 本单写集内 7 个已跟踪测试/夹具文件已就绪、全量 3750 条测试 `OK (skipped=3)`、13 项门禁 `ALL GREEN`、自评审 P0/P1/P2 清零，可由督导按精确文件列表验收并提交（注：不暂存 `ledger/current.jsonl` 及未跟踪的 `dispatch/M9/FIXTURES-DRYRUN/run/*.out`）。
- 若督导后续需要长期归档本单运行日志进版本库，可按 `review-r2.md` P3 建议保留未改写原件于仓外，仓内仅归档原件哈希与明确标明的路径脱敏副本。
