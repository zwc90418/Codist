# DRW-0059 rev1 干跑记录

drawing_hash: 6294d0b699e0fe54202ccb20fa2c59e4dbed09308d259b9b9fdd005a064c1990
at: 2026-12-02T09:57:00+08:00

> 本记录只覆盖注册前干跑（图纸校验与既有门禁）。10 条 AC case 命令（C-01..C-10）与只读走查 C-11
> 是施工后由 worker 实跑的证据，干跑不声称执行过它们；`supervisor_bundle.py`、`supervisor_resume.py`、
> `supervisor_dispatch_wiring.py` 与三个测试模块都是施工交付物。

## 缺口清单与逐条处置

1. `AC-229/230/231` 的 10 条 `unittest` 目标在树里不存在（`closure check --milestone M10B` 的 `E_AC_UNREACHABLE`）。
2. 缺 `reviews/DRW-0059.rev1.placeholder.json` 或等价评审记录（`E_PLACEHOLDER_MISSING`）。
3. 缺 `confirmation` 签名（`E_CONFIRMATION_MISSING`）。
4. 缺本干跑记录（`E_DRY_RUN_MISSING`）。

| 编号 | 缺口 | 处置 |
|---|---|---|
| 1 | 10 条测试目标不存在 | 由 T01–T03 交付三个测试模块后实跑；干跑按施工前基线记录，不提前声称通过 |
| 2 | 缺占位 | 已落 `reviews/DRW-0059.rev1.placeholder.json`，绑定本稿 `drawing_hash 6294d0b699e0fe54202ccb20fa2c59e4dbed09308d259b9b9fdd005a064c1990` |
| 3 | 缺签名 | 已按 supervisor 代签写入 `confirmation`，`capability_ref = operator@2026-12-02T09:35+08:00:m10b-succession#DRW-0059-rev1` |
| 4 | 缺干跑记录 | 本文件即处置，注册前已落盘 |

## 预算与写集的干跑核对

- 新模块一律 ≤ `arch.line_limit` 400：`supervisor_bundle.py`（180–280）、`supervisor_resume.py`、`supervisor_dispatch_wiring.py`。
- 既有文件**净增 ≤0**：`supervisor_wake.py`（400→≤400）、`supervisor.py`（400→≤400）；不改 `code_bundle.py`。
- 写集：`src/codist/supervisor_bundle.py`（新）、`src/codist/supervisor_resume.py`（新）、
  `src/codist/supervisor_dispatch_wiring.py`（新）、`src/codist/supervisor_wake.py`、`src/codist/supervisor.py`、
  `tests/test_supervisor_bundle.py`（新）、`tests/test_supervisor_resume.py`（新）、
  `tests/test_supervisor_dispatch_wiring.py`（新）。
- 不写 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`、`drawings/REGISTRY.json`；
  不碰并行图写集 `src/codist/review*.py`、`src/codist/closure*.py`、`src/codist/drawing*.py`。
- 不新增事件类型、不改图队列 schema、不新增任务状态（复用既有 `proposal.decided`）。

## 干跑命令

- `py -X utf8 -m codist.drawing check drawings/DRW-0059.md --root . --stage list` → 仅 `E_DRY_RUN_MISSING`（本文件即处置）
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → exit 0（`W_ARCH_BUDGET_UNCALIBRATED` 为既有 warning）
- `py -X utf8 -m codist.closure check --milestone M10B --now 2026-12-02T09:40+08:00` → 102 条缺口（施工前基线）
