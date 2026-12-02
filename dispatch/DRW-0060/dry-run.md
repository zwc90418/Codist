# DRW-0060 rev1 干跑记录

drawing_hash: ae96c24ec39071568bbf3e2bd9d23fb293ef5192a5125d355d6c8fe6abadc017
at: 2026-12-02T10:05:00+08:00

> 本记录只覆盖注册前干跑（图纸校验与既有门禁）。14 条 C-01..C-14 是施工后由 worker 实跑的证据，
> 干跑不声称执行过它们；`debt_extension.py`、`closure_review_debt.py`、`closure_exception_checks.py`
> 与三个测试模块都是施工交付物。

## 缺口清单与逐条处置

1. 4 个新测试模块不存在（`tests.test_debt_extension_contract` / `test_debt_extension_consumption` / `test_closure_review_debt` / `test_closure_exception_checks`）。
2. 缺 `reviews/DRW-0060.rev1.placeholder.json` 或等价评审记录（`E_PLACEHOLDER_MISSING`）。
3. 缺 `confirmation` 签名（`E_CONFIRMATION_MISSING`）。
4. 缺本干跑记录（`E_DRY_RUN_MISSING`）。
5. M10A 已收口，新图注册会被 `E_MILESTONE_NOT_READY` 拒绝。
6. 注册门要求当前 (PRD rev52, ARCH rev68) 的影响面记录。

| 编号 | 缺口 | 处置 |
|---|---|---|
| 1 | 4 个测试模块不存在 | 由 T01–T04 交付后实跑；干跑按施工前基线记录，不提前声称通过 |
| 2 | 缺占位 | 已落 `reviews/DRW-0060.rev1.placeholder.json`，绑定本稿 `drawing_hash ae96c24ec39071568bbf3e2bd9d23fb293ef5192a5125d355d6c8fe6abadc017` |
| 3 | 缺签名 | 已按 supervisor 代签写入 `confirmation`，`capability_ref = operator@2026-12-02T09:35+08:00:m10b-succession#M10A-override-DRW-0060` |
| 4 | 缺干跑记录 | 本文件即处置，注册前已落盘 |
| 5 | M10A 已收口 | 已写 `operator.override`（seq 1630，scope `DRW-0060` rev1），按 DRW-0055/M8 先例只放行本图，不动 plan、不改 REQ/AC |
| 6 | 影响面记录 | 已落 `arch/impacts/PRD-0001.rev52__ARCH-0001.rev68.json`（minor，模块清单新增，M10B 承接） |

## 预算与写集的干跑核对

- 新模块一律 ≤ `arch.line_limit` 400：`debt_extension.py`（≤160→≤240）、`closure_review_debt.py`（≤180）、`closure_exception_checks.py`（≤280）。
- 既有文件**净增 0**：`closure_debt.py` 428→≤428、`ledger_shapes.py` 605→≤605、`ledger_store.py` 423→≤423、`review_debt.py` 1985→≤1985。
- 写集：`src/codist/debt_extension.py`（新）、`src/codist/closure_review_debt.py`（新）、
  `src/codist/closure_exception_checks.py`（新）、`src/codist/closure_debt.py`、`src/codist/ledger_shapes.py`、
  `src/codist/ledger_store.py`、`src/codist/review_debt.py`、`tests/test_debt_extension_contract.py`（新）、
  `tests/test_debt_extension_consumption.py`（新）、`tests/test_closure_review_debt.py`（新）、
  `tests/test_closure_exception_checks.py`（新）、`tests/test_m10_debt.py`（仅替换失效诊断 + 新增一条反例）。
- 不写 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`docs/**`、`dispatch/**`、
  `src/codist/review*.py`、`src/codist/supervisor_*.py`、`ledger_core.py`、`grant.py`。

## 干跑命令

- `py -X utf8 -m codist.drawing check drawings/DRW-0060.md --root . --stage list` → 仅 `E_DRY_RUN_MISSING`（本文件即处置）
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → exit 0
- `py -X utf8 -m codist.closure_debt --milestone M10A --now 2026-12-02` → 施工前基线仍为 7 笔 blocked（本图目标）
