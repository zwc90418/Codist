# DRW-0058 rev1 干跑记录

drawing_hash: e69a31194aae6be20f4c15332e8255ed6a73790f52a7fb33816a77d697439bdc
at: 2026-12-02T09:55:00+08:00

> 本记录只覆盖注册前干跑（图纸校验与既有门禁）。8 条 C-01..C-08 是施工后由 worker 实跑的证据，
> 干跑不声称执行过它们；`closure_policy.py`、`gate_pairing.py`、`cross_dispatch_prior.py`、
> `tests/test_m10_gate_consistency.py`、`tests/test_m10_cross_dispatch.py` 都是施工交付物。

## 缺口清单与逐条处置

1. `AC-221`（5 条）与 `AC-228`（3 条）的 `unittest` 目标在树里不存在（`closure check --milestone M10B` 的 `E_AC_UNREACHABLE`）。
2. 缺 `reviews/DRW-0058.rev1.placeholder.json` 或等价评审记录（`E_PLACEHOLDER_MISSING`）。
3. 缺 `confirmation` 签名（`E_CONFIRMATION_MISSING`）。
4. 缺本干跑记录（`E_DRY_RUN_MISSING`）。

| 编号 | 缺口 | 处置 |
|---|---|---|
| 1 | 8 条测试目标不存在 | 由 T01–T03 交付 `tests/test_m10_gate_consistency.py` 与 `tests/test_m10_cross_dispatch.py` 后实跑；干跑按施工前基线记录，不提前声称通过 |
| 2 | 缺占位 | 已落 `reviews/DRW-0058.rev1.placeholder.json`，绑定本稿 `drawing_hash e69a31194aae6be20f4c15332e8255ed6a73790f52a7fb33816a77d697439bdc` |
| 3 | 缺签名 | 已按 supervisor 代签写入 `confirmation`，`capability_ref = operator@2026-12-02T09:35+08:00:m10b-succession#DRW-0058-rev1` |
| 4 | 缺干跑记录 | 本文件即处置，注册前已落盘 |

## 预算与写集的干跑核对

- 新模块一律 ≤ `arch.line_limit` 400：`closure_policy.py`、`gate_pairing.py`、`cross_dispatch_prior.py`。
- 既有文件净增预算（需督导登记 M10B 棘轮额度）：`closure.py` 1500→≤1513（+13）、`closure_model.py` 930→≤936（+6）、
  `drawing_checks.py` 2358→≤2362（+4）、`ledger_core.py` 1102→≤1106（+4）、`submit.py` 712→≤726（+14）；
  `ledger_shapes.py` 净增 0；`plan_inputs.py` 净减约 58 行（退役 replay-basis）。
- 写集：`src/codist/closure_policy.py`（新）、`src/codist/gate_pairing.py`（新）、`src/codist/cross_dispatch_prior.py`（新）、
  `src/codist/closure.py`、`src/codist/closure_model.py`、`src/codist/drawing_checks.py`、`src/codist/ledger_core.py`、
  `src/codist/ledger_shapes.py`、`src/codist/plan_inputs.py`、`src/codist/submit.py`、`src/codist/dispatch.py`、
  `tests/test_m10_gate_consistency.py`（新）、`tests/test_m10_cross_dispatch.py`（新）、`tests/test_closure_replay_basis.py`。
- 不写 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`、`docs/closure/replay-basis/**`、
  `drawings/REGISTRY.json`，也不碰并行图的 `src/codist/review*.py` 与 `src/codist/supervisor_*.py`。

## 干跑命令

- `py -X utf8 -m codist.drawing check drawings/DRW-0058.md --root . --stage list` → 仅 `E_DRY_RUN_MISSING`（本文件即处置）
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → exit 0（`W_ARCH_BUDGET_UNCALIBRATED` 为既有 warning）
- `py -X utf8 -m codist.closure check --milestone M10B --now 2026-12-02T09:40+08:00` → 102 条缺口（施工前基线）
