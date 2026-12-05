# 一轮只读自评审任务（review-r1）：清零 4 模块 10 条预存红（dispatch/M9/FIXTURES-DRYRUN）

你正在对 `dispatch/M9/FIXTURES-DRYRUN` 按派工书 `dispatch/M9/FIXTURES-DRYRUN/prompt.md` 与裁定 `dispatch/M9/FIXTURES-DRYRUN/ruling-1.md` 实施的全部修改做只读自评审。

## 约束（必读）

- **只读，严禁修改任何文件，严禁运行测试套件（`unittest` / `pytest` / `gates.py` 会挂死）**。
- 必须明确给出 `P0 / P1 / P2 / P3` 计数（若为 0 请逐项写出 `P0: 0, P1: 0, P2: 0, P3: N`），每条 finding 附精确 `file:line`、根因与修复建议。

## 授权写集与允许修法核对基准

依据 `dispatch/M9/FIXTURES-DRYRUN/prompt.md` 与 `dispatch/M9/FIXTURES-DRYRUN/ruling-1.md`：

- **写集**：`tests/test_artifact_closure.py`、`tests/test_change_dependency_e2e.py`、`tests/test_plan_segments.py`、`tests/test_capability_claim_binding.py`、`tests/test_code_capability_trace.py`、`tests/test_ledger_query.py`（R1 扩写集新增），以及它们引用的测试夹具文件（`tests/fixtures/**`）。
- **禁改**：`src/**`、`drawings/**`、`ledger/**`、`prd/**`、`arch/**`、`docs/**`、`run/**`、`tests/test_layers.py`、`tests/support.py`（注：`ledger/current.jsonl` 的 1 行工作区改动是派工前既有状态，本任务未触碰）。
- **四条允许修法**：
  1. 干跑夹具 `at` 改为不晚于注册时刻（`confirmation.at`），处置列不含 `open/TODO/待定/未处置`；不放宽 `E_DRY_RUN_OPEN`、不删/跳过用例、不弱化断言。
  2. 两份测试文件仅去开头 3 字节 UTF-8 BOM（`EF BB BF`），其余字节一字不动。
  3. `tests/test_plan_segments.py` 的 `DISPLAY_REFERENCES` 为 `tests/test_ledger_query.py` 精确登记 5 行 `current.jsonl` 注释引用（不进 `DIRECT_ACCESS_ALLOWLIST`、不加通配、不放宽匹配规则）。
  4. 照 `tests/test_ledger_busy.py:68` 先例，把 `tests/test_ledger_query.py` 顶层静态导入 `from codist import ledger as ledger_cli` 换为进程内 `importlib.import_module("codist.ledger")` 获取引用（在两处使用点 `_run_inprocess` / `_run_inprocess_at` 的 `with` 块前取引用，避免触发 `Path.open`/`builtins.open` patch 干扰；不改任何断言语义）。

## 本次实际修改的 7 个文件

1. `tests/test_artifact_closure.py`（+1/-1）：L514 干跑记录 `at: 2026-11-24T20:00:00+08:00` → `at: 2026-11-03T00:00:00Z`（与 L503 `confirmation.at = 2026-11-03T00:00:00.000Z` 对齐，满足 `at <= confirmation.at`）。
2. `tests/fixtures/amend-cycle/dispatch/DRW-9002/dry-run.md`（+1/-1）：L4 `at: 2026-11-24T20:00:00+08:00` → `at: 2026-11-05T00:00:00Z`（与 `DRW-9002.md:366` `confirmation.at = 2026-11-05T00:00:00.000Z` 对齐；L17 处置已是明确中文说明，未命中未决关键词）。
3. `tests/fixtures/scope-change/dispatch/DRW-9004/dry-run.md`（+1/-1）：L4 `at: 2026-11-24T20:00:00+08:00` → `at: 2026-11-05T00:00:00Z`（与 `DRW-9004.md:254` `confirmation.at = 2026-11-05T00:00:00.000Z` 对齐；L17 处置已是明确中文说明）。
4. `tests/test_capability_claim_binding.py`（仅删开头 3 字节 BOM：`5166 -> 5163` 字节，其余字节完全一致）。
5. `tests/test_code_capability_trace.py`（仅删开头 3 字节 BOM：`12395 -> 12392` 字节，其余字节完全一致）。
6. `tests/test_ledger_query.py`（+5/-1）：新增 `import importlib`、移除顶层 `from codist import ledger as ledger_cli`，在 `_run_inprocess` 与 `_run_inprocess_at` 的 `with` 块前通过 `ledger_cli = importlib.import_module("codist.ledger")` 获取模块引用；其余代码与所有断言一字未改。
7. `tests/test_plan_segments.py`（+8/-0）：在 `DISPLAY_REFERENCES` 为 `tests/test_ledger_query.py` 精确登记 5 行含 `current.jsonl` 的注释行，未修改 `DIRECT_ACCESS_ALLOWLIST` 与校验逻辑。

## 已落盘证据（请一并只读核对）

全部在最终编辑后顺序跑完并落盘于 `dispatch/M9/FIXTURES-DRYRUN/run/`：

- `01-c01.out`（C-01：`tests.test_artifact_closure` + `tests.test_change_dependency_e2e`）：`exit=0`，`Ran 47 tests in 3.936s / OK`
- `02-c02.out`（C-02：`tests.test_layers` + `tests.test_plan_segments` + `tests.test_ledger_query`）：`exit=0`，`Ran 25 tests in 38.862s / OK`
- `03-c03.out`（C-03：`tests.test_code_capability_trace` + `tests.test_capability_claim_binding`）：`exit=0`，`Ran 22 tests in 31.973s / OK`
- `04-c04-gates.out`（C-04：`dispatch/M9/gates.py --milestone M8 --no-suite`）：`exit=0`，13 条门禁全 `exit=0`，末行 `ALL GREEN`
- `05-c05-full-suite.out`（C-05：`unittest discover -s tests -t .`）：`exit=0`，`Ran 3750 tests in 1461.518s / OK (skipped=3)`

## 重点评审维度

1. 是否严格遵守写集与禁改边界（零越界改动，未弱化任何门禁/断言/常量）。
2. 十条预存红是否逐条定位准确、修法最小且合规（特别核查 `test_ledger_query.py` 改动是否在 `with patch(open)` 之前取模块、是否仍存在其他静态导入或测试副作用）。
3. 两份去 BOM 文件是否确为严格仅去 3 字节 BOM、无换行符或正文变更。
4. `test_plan_segments.py` 的 5 行登记是否与 `test_ledger_query.py` 实际注释精确对应且未放宽校验规则，以及 CRLF/LF 风格是否与原文件一致。
5. C-01..C-05 落盘证据是否真实、完整、与声明一致。

请输出结构化评审意见与最终 `P0 / P1 / P2 / P3` 计数。
