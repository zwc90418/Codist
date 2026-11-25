root agent idle; waiting up to 2h0m0s for 1 background task(s)
已完成 P2-1（[supervisor.py](file:///F:/codist/src/codist/supervisor.py#L26-L27) 与 [test_supervisor_budget.py](file:///F:/codist/tests/test_supervisor_budget.py#L272-L280)）与 P2-2（[codes.py](file:///F:/codist/src/codist/codes.py#L264-L267) 与 [DRAWING-CODES.md](file:///F:/codist/docs/DRAWING-CODES.md#L619)）修复，并完成全部 T01 验收命令（`run/14-*` 5/5 退 0、`run/15-targeted.out` 36/36 OK、`run/15-arch-check.out` 退 0 且无 `W_ARCH_PLANNED_MATERIALIZED`）。

目前正在后台运行独立复审 `codex-r8`，落盘后继续核验并写 [report.md](file:///F:/codist/dispatch/DRW-0025/T01/report.md)。
首轮 `codex-r8` 确认 `codex-r7` 两条 P2 与全部收据无实现问题，仅指出 [review-task-r8.md](file:///F:/codist/dispatch/DRW-0025/T01/review-task-r8.md#L24) 题面把 `≤400 行` 误泛化到了存量码表文档 `docs/DRAWING-CODES.md`。已按 [DRW-0025.md](file:///F:/codist/drawings/DRW-0025.md#L38-L40) 合同修正题面口径并重跑 `codex-r8`，等待独立复审结果落盘。
**结论：裁定 R3（`fix-only`）两条 P2 已全部修复，独立复审 `codex-r8` 通过（`verdict=pass`，`P0=0 / P1=0 / P2=0 / P3=0`），已落盘完工报告 [report.md](file:///F:/codist/dispatch/DRW-0025/T01/report.md)（`STATUS: done`）。**

### 本轮只改的 4 个授权文件

| 问题 | 文件 | 改动 |
|---|---|---|
| P2-1 关掉长选项缩写 | [supervisor.py](file:///F:/codist/src/codist/supervisor.py#L26-L27) | 顶层 `_Parser` 增加 `allow_abbrev=False` |
| P2-1 负例回归 | [test_supervisor_budget.py](file:///F:/codist/tests/test_supervisor_budget.py#L272-L280) | 新增 `check-config --he` 与 `run --he` 负例（退 2、空 stdout、stderr 含 `E_FIELD_OUT_OF_RANGE`、工作区不变）；保留 `--help` 退 0、`doctor._capture_parser` 与未实现子命令用例 |
| P2-2 修正码表 `fix` | [codes.py](file:///F:/codist/src/codist/codes.py#L264-L267) | `E_SUPERVISOR_BUDGET_ACTION` 改为「人工 `--action kill` 立即回收进程树；`--action extend` 必须带正整数 `--extra-seconds`；只有无人响应时的自动回收才须同时满足失联宽限与 `timeout_s`」 |
| P2-2 同步文档 §9.9 | [DRAWING-CODES.md](file:///F:/codist/docs/DRAWING-CODES.md#L619) | 逐字同步同一句 `fix`；其余条目与顺序未动 |

### 验收与评审收据

- **T01 五条 `steps[].run.cmd`**：全部 `exit=0`，落盘 [14-c01-roundtrip.out](file:///F:/codist/dispatch/DRW-0025/T01/run/14-c01-roundtrip.out) ～ [14-c05-unknown-subcommand.out](file:///F:/codist/dispatch/DRW-0025/T01/run/14-c05-unknown-subcommand.out) 并追加至 [gates.log](file:///F:/codist/dispatch/DRW-0025/T01/run/gates.log#L30-L36)。
- **定向 5 组测试**：`Ran 36 tests in 3.656s — OK`（`exit=0`），见 [15-targeted.out](file:///F:/codist/dispatch/DRW-0025/T01/run/15-targeted.out)。
- **架构检查**：`exit=0`，仅 `W_ARCH_BUDGET_UNCALIBRATED`，无 `W_ARCH_PLANNED_MATERIALIZED`，见 [15-arch-check.out](file:///F:/codist/dispatch/DRW-0025/T01/run/15-arch-check.out)。
- **独立复审**：[codex-r8.json](file:///F:/codist/dispatch/DRW-0025/T01/codex-r8.json) / [codex-r8.md](file:///F:/codist/dispatch/DRW-0025/T01/codex-r8.md) 均为 `verdict=pass`、`P0=P1=P2=P3=0`。
- **终态回执**：[report.md](file:///F:/codist/dispatch/DRW-0025/T01/report.md) 已逐份引用 `codex-r7.md`、`codex-r8.md`、`run/12-*`、`run/13-*`、`run/14-*`、`run/15-*` 并保留督导指定的三条已知残留；本轮未碰其他文件、未写 Git、未跑 `--stage full`。
