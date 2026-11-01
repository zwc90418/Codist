# 派工记录：DRW-0002 / T10

| 项 | 值 |
|---|---|
| 合同 | `drawings/DRW-0002.md` rev15（`3e0cc28c…`，seq 61） |
| 任务 | T10「收口」（integration，依赖 T01…T09） |
| 前置 | T01–T09 收口；**827 tests OK / 0 skip**；账本 63 事件；PRD **rev12** |
| 派工时 HEAD | `af7725a` |
| 任务书 | `dispatch/DRW-0002/T10/prompt.md` |
| 施工者 | DSH 子代理 `49a49201-6d29-4c36-933f-69acb87740bc` |
| 派工时间 | 2026-11-01 18:05 +08 |

## 交付

- `tests/test_contract_e2e.py`（真仓库端到端）
- `tests/test_install_clean_env.py`（venv 干净安装 + `plan --write/--check`）
- `dispatch/DRW-0002/receipt.md`（C-01…C-17 收据）

## 写权限

- `created`：两份新测试、图级收据、本任务夹具。
- `writes`：`docs/PROGRESS.md`（C-01 产物）。
- 禁止：`src/**`、`prd/**`、`drawings/**`、`reqdiscuss/**`、`ledger/**`、别的任务文件。

## 已知风险

- C-16 需要 venv 里能 `pip install -e . --no-build-isolation`；本机若无网/缺 setuptools，允许标 `skipUnless` 但收据必须写“未证明”，不许假装通过。
- C-01 `plan --write` 会改 `docs/PROGRESS.md`；它若变化要单独说明，不许把它当“进度已完成”的声明。
- C-09 的夹具是 `tests/fixtures/scope-drift/import-only.diff`，当前实测 0，别改夹具。
