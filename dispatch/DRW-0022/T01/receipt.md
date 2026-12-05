# DRW-0022/T01 任务收据：搭便车解耦（REQ-156 / REQ-157，AC-182 / AC-183）

**结论**：已完成并提交（`11e531f`，前置契约立项 T0 提交 `62c84c8`）；`gpt-6.2-astra` 四轮收敛至 `P0=0 P1=0 P2=0 P3=0`（pass）；定向与回归全绿。

## 1. 任务目标

- 迁出 `drawing_codes.OTHER_CODES` 至 `codes.py` 腾余量，保持全仓拒绝码不变；
- 新建 `src/codist/debt_due.py`，将原绑 `arch_rev` 的三张 ARCH 侧例外表（`arch/layers-allowlist.json`、`arch/clock-allowlist.json`、`arch/ratchet.json` 行内 `due`）改用双锚 `M<N>[A-Z]?@YYYY-MM-DD`，并在 `closure.py` 接入三表双锚与 `drawings/RUN-DEBT.json` 畸形/过期收口拦截；
- 仅在 `codist.arch check` CLI 对已登记 `planned` 且在 `target_state` 内的落盘模块给 `W_ARCH_PLANNED_MATERIALIZED`（warning，exit 0），`arch register` 与收口保持严格；
- 为老图 `amend`（顶层 `@7`、`revision >= 2`）提供显式 `legacy_schema` 任务级继承（去键与父快照逐字节一致按父版规则验，篡改/冒报报 `E_LEGACY_TASK_MODIFIED`，`rev1` 禁用）。

## 2. 交付文件

- 新增：`src/codist/debt_due.py`（183 行）、`tests/test_gate_decoupling.py`（867 行）；
- 修改：`src/codist/codes.py`、`src/codist/drawing_codes.py`（-83 行，净增 ≤ 0）、`src/codist/arch_model.py`、`src/codist/arch.py`、`src/codist/arch_register.py`、`src/codist/arch_layers.py`（-3 行，净增 ≤ 0）、`src/codist/arch_clock.py`、`src/codist/arch_review.py`、`src/codist/closure.py`、`src/codist/plan_inputs.py`、`src/codist/declarations.py`、`src/codist/drawing_schema.py`（净增 0）、`src/codist/drawing_checks.py`（-8 行，净增 ≤ 0）、`src/codist/drawing_registry.py`（-13 行，净增 ≤ 0）；
- 同步：`docs/DRAWING-CODES.md`、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_capability_claim_binding.py`（B-03 计数同步）、`tests/test_arch_clock_shape.py`、`tests/test_arch_layer_imports.py`、`tests/test_arch_review.py`、`tests/test_arch_v4_gates.py`（B-04 夹具同步）；
- 证据目录：`dispatch/M7B/T1/`、`dispatch/M7B/T1-FIX/`。

## 3. 验收命令与退出码

| 命令 | 退出码 | 结果与证据 |
|---|---:|---|
| `{python} -m unittest tests.test_gate_decoupling -v` | 0 | 8/8 OK（`dispatch/M7B/T1-FIX/run/01-test-gate-decoupling.out`） |
| 定向 11 模块（含 `test_gate_decoupling` / `test_arch_models_declared` / `test_code_capability_trace` / `test_drawing_codes_have_fix` / `test_layers` / `test_capability_claim_binding` 等） | 0 | 149 tests OK（2 skipped，`dispatch/M7B/T1-FIX/run/02-targeted.out`） |
| `{python} -m codist.doctor` | 0 | 全项 ok（`dispatch/M7B/T1-FIX/run/04-doctor.out`） |
| `{python} -m codist.arch check arch/ARCH-0001.md`（T1-FIX 时点 / T0 注册后） | 2 → 0 | T1 提交时仅因 T0 未注册 PRD rev35 退 2；T0（`62c84c8`）注册后转 0（`dispatch/M7B/GREEN1/arch.out`） |

## 4. 评审轮次与结论

| 轮次 | 模型 | 结论 | 证据路径 |
|---|---|---|---|
| r1 | `gpt-6.2-astra` | fail（P0=0 / P1=5 / P2=3 / P3=0） | `dispatch/M7B/T1/review/codex-r1.md` |
| r2 | `gpt-6.2-astra` | fail（复核 r1 修复，收敛剩余项） | `dispatch/M7B/T1-FIX/review/codex-r2.md` |
| r3 | `gpt-6.2-astra` | fail（1 P1：顶层 `@7` 交付物追溯过滤边界） | `dispatch/M7B/T1-FIX/review/codex-r3.md` |
| r4 | `gpt-6.2-astra` | **pass（P0=0 / P1=0 / P2=0 / P3=0）** | `dispatch/M7B/T1-FIX/review/codex-r4.md` |

## 5. 提交哈希

- 本任务提交：`11e531f`（`M7B T1：双锚债务、old drawing legacy_schema 与 planned 模块放行（astra r4 pass）`）
- 前置契约立项 T0：`62c84c8`（`M7B T0：PRD36/ARCH27/计划与 DRW-0022 注册（B-07 评审绕过）`）

## 6. 已知限制

- `FROZEN_LEGACY_DUES` 当前为空集（三张 ARCH 侧例外表无存量整数 `due`），存量整数兼容路径只对显式登记的身份开放；
- `arch_ratchet.py` 不在 T1 写集，行内 `due` 判定由 `arch_register.check_block` 与 `closure.check_debt_tables` 统一注入 `closed_milestones` 与 `today` 覆核；
- T1 执行期存在两处督导授权写集外测试夹具同步（`dispatch/M7B/BYPASSES.md` B-03、B-04），均只同步计数/夹具而不放宽断言；`debt_due.py` 仍标 `planned`，待督导在 T6 转正 ARCH rev28。
