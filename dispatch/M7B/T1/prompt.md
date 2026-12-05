# M7B T1：搭便车解耦（代码施工）

你是本仓 T1 worker。只做 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` 的 T1 写集；不碰 PRD/ARCH/图纸/账本/评审/REGISTRY/Git。不调用 codex，不写 `report.md`（评审落盘前只写 `draft-report.md`）。

## 必读

- `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` §2.3、§3 T1、§4、§5
- `AGENTS.md`
- `drawings/DRW-0022.md` 的 T01（任务合同/负例/交付物）
- 当前源码：`src/codist/codes.py`、`drawing_codes.py`、`arch_model.py`、`arch.py`、`arch_register.py`、`arch_layers.py`、`arch_clock.py`、`arch_review.py`、`closure.py`、`plan_inputs.py`、`declarations.py`、`drawing_schema.py`、`drawing_checks.py`
- 现有测试：`tests/test_arch_models_declared.py`、`test_code_capability_trace.py`、`test_drawing_codes_have_fix.py`、`test_layers.py`、`test_drawing_amend.py`、`test_arch_register.py`

## 允许写（只这些）

- `src/codist/codes.py`
- `src/codist/drawing_codes.py`（净增 ≤ 0）
- `src/codist/debt_due.py`（新建，domain，≤200 行）
- `src/codist/arch_model.py`
- `src/codist/arch.py`
- `src/codist/arch_register.py`
- `src/codist/arch_layers.py`（净增 ≤ 0）
- `src/codist/arch_clock.py`
- `src/codist/arch_review.py`
- `src/codist/closure.py`
- `src/codist/plan_inputs.py`
- `src/codist/declarations.py`
- `src/codist/drawing_schema.py`（只同行改）
- `src/codist/drawing_checks.py`（净增 ≤ 0）
- `docs/DRAWING-CODES.md`
- `docs/capability-baseline.json`
- `tests/test_code_capability_trace.py`
- `tests/test_gate_decoupling.py`（新建；覆盖设计 T1 测试清单）
- `dispatch/M7B/T1/**`

**禁区**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`OWNERS.json`、`arch/ratchet*`、`src/codist/closure_model.py`、`src/codist/review_debt.py`、`src/codist/portability.py`、`src/codist/next*.py`、Git。

## 实施要点

1. **腾余量（第 0 步）**：把 `drawing_codes.OTHER_CODES` 整块迁到 `codes.py`（domain），原处留一行再导出；`terminal_rows()` 与 `docs/DRAWING-CODES.md` 逐字同步测试保持全绿；`code_registry.KNOWN_REJECT_CODES` 不变。记录改前/改后行数。
2. **在建模块只在 CLI 宽松**：`arch_model.check_completeness(..., allow_planned_on_disk: bool = False)` 默认严格；只有 `codist.arch check` 传 `True`，对“已登记 `planned` 且在 `target_state` 内”的落盘文件报 `W_ARCH_PLANNED_MATERIALIZED`（warning，exit 0）；`arch register` 显式 `False`；收口严格。
3. **双锚三表**：`debt_due.parse_due` / `is_overdue` 支持 `M<N>[A-Z]?@YYYY-MM-DD`（含 `M7B`）；只改真正绑 `arch_rev` 的三张 ARCH 侧表：`arch/layers-allowlist.json`、`arch/clock-allowlist.json`、`arch/ratchet.json` 行内可选 `due`；存量整数只读兼容，新增整数写 `E_DEBT_DUE_BINDS_REV`。`closure.py` 经 `plan_inputs` 读三表并判“里程碑已收口或日期已过”；同时读 `drawings/RUN-DEBT.json`，`run_debt.load` 的 malformed 或 `is_expired` 即拒收口。**不要**改四张硬日期债表的格式。
4. **老图 `legacy_schema`**：`drawing_schema.TASK_KEYS` 加 `legacy_schema`；`declarations.effective_task_schema` 去字段后与父快照同名任务逐字节比对，相同按父版规则验，不同 `E_LEGACY_TASK_MODIFIED`；`rev1` 新图出现该字段即拒；父快照由调用方注入（domain 不读盘）。
5. **新码/文档/基线**：新码进 `drawing_codes.DRAWING_CODES` 与 `docs/DRAWING-CODES.md`，同步 `docs/capability-baseline.json` 与 `tests/test_code_capability_trace.py`；不得用 `--no-strict` 或删测试过门。
6. **测试**：新建 `tests/test_gate_decoupling.py`，覆盖：
   - 默认严格 vs CLI warn（`W_ARCH_PLANNED_MATERIALIZED` 只在 CLI）；
   - 双锚三态（升 ARCH 不阻断 / 里程碑收口即阻断 / 只过日期也阻断），含 `M7B@...`；
   - closure 拒绝锚在本里程碑的三表例外；`RUN-DEBT` malformed/expired 拒收口；
   - `legacy_schema` 正例、篡改反例、`rev1` 禁用；
   - `OTHER_CODES` 迁移后 `KNOWN_REJECT_CODES` 不变。
   用真实 CLI/临时根，不 mock 判定。

## 证据与验收

```text
py -3.12 -m unittest tests.test_gate_decoupling -v
py -3.12 -m unittest discover -s tests -t .
py -3.12 -m codist.arch check arch/ARCH-0001.md
py -3.12 -m codist.doctor
```

- 每条写 `run/01..04-*.out`，带 exit code；`arch check` 必须 0；全量必须 0 failed（skipped 可接受）。
- 若 T0 草稿未注册导致 `arch check`/`prd` 前置失败，记录真实错误，不要改 PRD/ARCH 去绕过；代码测试仍应可跑。
- 不改 Git；完成后写 `dispatch/M7B/T1/draft-report.md`，列改动 `file:line`、改前/改后行数、测试结果、未决项；回复 `T1_DONE` 或 `BLOCKED`。
