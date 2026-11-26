# 二轮只读自评审任务（review-r2）：清零 4 模块 10 条预存红（dispatch/M9/FIXTURES-DRYRUN）

你正在对 `dispatch/M9/FIXTURES-DRYRUN` 按一轮评审意见（`dispatch/M9/FIXTURES-DRYRUN/review-r1.md`）整改后的最终工作区与回执做**二轮只读复审**。

## 约束（必读）

- **只读，严禁修改任何文件，严禁运行测试套件（`unittest` / `pytest` / `gates.py` 会挂死）**。
- 必须明确给出 `P0 / P1 / P2 / P3` 计数（若为 0 请逐项写出 `P0: 0, P1: 0, P2: 0, P3: 0`），每条 finding 附精确 `file:line`、根因与修复建议。

## 针对 `review-r1.md` 全部意见（P2×1、P3×1）的逐条落实

1. **R1-P3（`tests/test_plan_segments.py` 换行符恢复 LF）**：
   - 已修：把 `tests/test_plan_segments.py` 的工作树 CRLF 全部恢复为 LF（`12606 -> 12351` 字节，`crlf=0, lf_only=255`），与 `HEAD` 及 `.gitattributes` 完全一致；相对 `HEAD` 的逐字节差异仅剩新增的 8 行精确 `DISPLAY_REFERENCES` 登记。
2. **R1-P2（回执缺少展开后的实际命令与进程退出码）**：
   - 已修：在恢复 `tests/test_plan_segments.py` LF 之后，使用 Python `subprocess.run` 直接顺序重跑全部 5 条证据命令，不再经由 PowerShell `@pyArgs` 包装，将每条命令的完整展开参数（`COMMAND:`）、真实进程退出码（`EXIT_CODE:`）及原始 `STDOUT`/`STDERR` 落盘到 `dispatch/M9/FIXTURES-DRYRUN/run/`：
     - `01-c01.out`：`EXIT_CODE: 0`，`Ran 47 tests in 4.341s / OK`
     - `02-c02.out`：`EXIT_CODE: 0`，`Ran 25 tests in 39.364s / OK`
     - `03-c03.out`：`EXIT_CODE: 0`，`Ran 22 tests in 30.307s / OK`
     - `04-c04-gates.out`：`EXIT_CODE: 0`，13 条门禁全 `exit=0`，末行 `ALL GREEN`
     - `05-c05-full-suite.out`：`EXIT_CODE: 0`，`Ran 3750 tests in 1479.574s / OK (skipped=3)`

## 写集与十条红状态汇总（与 R1 一致，无新增写集外改动）

- 仅改动写集内 7 个文件：
  1. `tests/test_artifact_closure.py`（+1/-1，LF）
  2. `tests/fixtures/amend-cycle/dispatch/DRW-9002/dry-run.md`（+1/-1，LF）
  3. `tests/fixtures/scope-change/dispatch/DRW-9004/dry-run.md`（+1/-1，LF）
  4. `tests/test_capability_claim_binding.py`（仅去 3 字节 BOM，`5166 -> 5163`，LF）
  5. `tests/test_code_capability_trace.py`（仅去 3 字节 BOM，`12395 -> 12392`，LF）
  6. `tests/test_ledger_query.py`（+5/-1，仅改 `codist.ledger` 导入方式至两处 `with` 块前经 `importlib.import_module("codist.ledger")` 取引用，LF）
  7. `tests/test_plan_segments.py`（+8/-0，精确登记 5 行注释到 `DISPLAY_REFERENCES`，已恢复为全 LF）
- `src/**`、`drawings/**`、`prd/**`、`arch/**`、`docs/**`、`run/**`、`tests/test_layers.py`、`tests/support.py` 零改动；`ledger/current.jsonl` 仍为派工前既有状态，未触碰；未执行任何 Git 写操作。

请复核 R1-P2、R1-P3 是否彻底清零，核对 5 份回执与 7 份文件最终状态，并给出最终 `P0 / P1 / P2 / P3` 计数。
