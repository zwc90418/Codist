# 派工记录：DRW-0002 / T09

| 项 | 值 |
|---|---|
| 合同 | `drawings/DRW-0002.md` rev15（`3e0cc28c…`，seq 61），钉 PRD rev11（现行 rev12 只加术语表） |
| 任务 | T09「账本封套与缓存等价」（REQ-01/02；AC-02/03/04） |
| 前置 | T01–T08 收口；**814 tests OK / 0 skip**；账本 63 事件 |
| 派工时 HEAD | `1c9f921` |
| 任务书 | `dispatch/DRW-0002/T09/prompt.md` |
| 施工者 | DSH 子代理（干净上下文；派工后补 id） |
| 派工时间 | 2026-11-01 17:50 +08 |

## 期望的 C 表（合同原文）

| C | 命令 | 退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_ledger_schema` | 0 |
| C-02 | `{python} -m codist.ledger verify --schema` | 0（11 字段 / 31 类 / 63 事件） |
| C-03 | `{python} -m codist.ledger verify --payload-limit` | 0 |
| C-04 | `{python} -m unittest tests.test_ledger_head` | 0 |
| C-05 | `{python} -m codist.ledger verify --full` | 0 |

## 写权限

- `authority_of` → `ledger#main`、`ledger_core#envelope_report`。
- `created` → 两份新测试 + 两个夹具根。
- 禁止：`ledger_store.py`（T01）、`docs/**`、`prd/**`、`drawings/**`、`ledger/**`（真账本只读）。

## 已知风险

- D-03 若需要改 `ledger_store` 才能证明“删除/改坏 HEAD 不追加 `system.recovered`”，那是合同缺口 → proposal，不许越权。
- `verify --schema` 不得用 HEAD 快照代替全量段，否则 C-01 的正向用例会掩盖链问题。
- 夹具是账本根目录（含 `current.jsonl` 与可选 `HEAD.json`），要能被 `Ledger(root)` 直接读；不借用真仓库账本。
