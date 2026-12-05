# DRW-0057 rev1 干跑记录

drawing_hash: 79431c246dbf73fd6fa3dfeafd2ae5bb4a16788a4f38d36f2bcfdf294b745daf
at: 2026-12-01T09:11:05+08:00

> 本记录只覆盖注册前干跑（图纸校验与既有门禁）。17 条 C-01..C-17 是施工后由 worker 实跑的证据，
> 干跑不声称执行过它们；`docs/teaching/M10A.json`、四个测试模块与五份新增文档同样是施工交付物。

## 缺口清单与逐条处置

1. M10A 的 43 条收口缺口（REQ-193/196/197/198 与 AC-219/222/223/224 未被任何已注册图覆盖、
   17 条测试模块不存在、缺 `docs/teaching/M10A.json`）
2. 缺 rev1 评审记录或占位（E_PLACEHOLDER_MISSING）
3. full 阶段要求 confirmation（E_CONFIRMATION_MISSING）

| 编号 | 缺口 | 处置 |
|---|---|---|
| 1 | M10A 43 条未收口 | 本图就是 M10A 收口器图：四任务分别认领 AC-219/222/223/224，施工与验收后由 `codist.closure check --milestone M10A` 复跑清零；干跑不声称已清零 |
| 2 | 缺评审记录 | 已落合法占位 `reviews/DRW-0057.rev1.placeholder.json`（`codist/placeholder@1`，绑定本稿 drawing_hash 79431c246dbf73fd6fa3dfeafd2ae5bb4a16788a4f38d36f2bcfdf294b745daf） |
| 3 | 缺 confirmation | 已按 supervisor 代签写入，`capability_ref = operator@2026-12-01T08:15+08:00:m10b-doc-review-req`（操作员 2026-12-01T08:15 批准的 A 方案授权串） |

## 预算与写集的干跑核对

- 新建模块一律 ≤ `arch.line_limit` 400：`rebind.py`、`drawing_rituals.py`、`test_isolation.py`、
  `supervisor_close_packet.py`、`closure_debt.py`。
- 既有 `src/codist/*.py`：本图不新增锚点、不调棘轮；ARCH rev57 的基线已结算到实测
  （`channel_adapter` 475、`supervisor_judge` 706、`worker` 464、`ledger_core` 1104、`ledger_store` 413）。
- 写集：四个测试模块、五份新增文档（`docs/M10A-runtime-disposition.md`、`docs/M10A-debt-reconciliation.md`、
  `README.md`、`CHANGELOG`、`LICENSE`）、`docs/PROGRESS.md` 由生成器重算、`docs/teaching/M10A.json`。
- 不写 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`drawings/REGISTRY.json`。

## 干跑命令

- `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → 只余 `E_PLACEHOLDER_MISSING`
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
- `py -X utf8 -m codist.closure check --milestone M10A` → 43 条缺口（施工前基线，本图目标）
