# DRW-0056 rev1 干跑记录

drawing_hash: 8357e21bd20bfd62e09621946ba639b6aa99b8a332e0bb9b6503d97f82e93b49
at: 2026-12-02T09:45:00+08:00

> 本记录只覆盖注册前干跑（图纸校验与既有门禁）。12 条 C-01..C-12 是施工后由 worker 实跑的证据，
> 干跑不声称执行过它们；`src/codist/review_transport.py`、`src/codist/doc_review.py`、
> `tests/test_doc_review_run.py` 都是施工交付物。

## 缺口清单与逐条处置

1. `AC-233/234/235` 的 12 条 `unittest` 目标在树里不存在（`closure check --milestone M10B` 的 `E_AC_UNREACHABLE` 里属本图 12 条）。
2. 缺 `reviews/DRW-0056.rev1.placeholder.json` 或等价评审记录（`E_PLACEHOLDER_MISSING`）。
3. 缺 `confirmation` 签名（`E_CONFIRMATION_MISSING`）。
4. 缺本干跑记录（`E_DRY_RUN_MISSING`）。

| 编号 | 缺口 | 处置 |
|---|---|---|
| 1 | 12 条测试目标不存在 | 由 T01–T03 交付 `tests/test_doc_review_run.py` 后实跑；干跑按施工前基线记录，不提前声称通过 |
| 2 | 缺占位 | 已落 `reviews/DRW-0056.rev1.placeholder.json`，绑定本稿 `drawing_hash 8357e21bd20bfd62e09621946ba639b6aa99b8a332e0bb9b6503d97f82e93b49` |
| 3 | 缺签名 | 已按 supervisor 代签写入 `confirmation`，`capability_ref = operator@2026-12-02T09:35+08:00:m10b-succession#DRW-0056-rev1` |
| 4 | 缺干跑记录 | 本文件即处置，注册前已落盘 |

## 预算与写集的干跑核对

- 新模块一律 ≤ `arch.line_limit` 400：`review_transport.py` 估算 70–100、`doc_review.py` 估算 200–320。
- 既有文件不越 rev67 锚：`review.py` 2090（全程净增 ≤0）、`review_channel.py` 1402（净减 25–50）、
  `review_model.py` 616、`milestones.py` 948、`review_checks.py` 1817（均净增 ≤0）。
- 写集：`src/codist/review_transport.py`（新）、`src/codist/doc_review.py`（新）、`src/codist/review.py`、
  `src/codist/review_channel.py`、`src/codist/review_model.py`、`src/codist/milestones.py`、
  `src/codist/review_checks.py`、`tests/test_doc_review_run.py`（新）。
- 不写 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`、`drawings/REGISTRY.json`。
- 新模块按 `arch.module.provisional`（`review_transport`→`io`、`doc_review`→`service`）在写源文件前由督导登记，
  不在图纸里改 ARCH 正文。

## 干跑命令

- `py -X utf8 -m codist.drawing check drawings/DRW-0056.md --root . --stage list` → 仅 `E_DRY_RUN_MISSING`（本文件即处置）
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → exit 0（`W_ARCH_BUDGET_UNCALIBRATED` 为既有 warning）
- `py -X utf8 -m codist.closure check --milestone M10B --now 2026-12-02T09:40+08:00` → 102 条缺口（施工前基线）
