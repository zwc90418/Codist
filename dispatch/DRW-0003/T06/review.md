# 评审：DRW-0003 / T06

> 对象：事件消费者 `closed_milestones`（`drawings/DRW-0003.md` T06）。
> 施工：DSH 子代理 `f516ec13`。评审：codex `gpt-6-astra` / high，两轮。

## 结论

**能收。** 第一轮 P1（`prd_revision.py` 470 行例外未登记）+ P2（收据写机器绝对路径）；
rev9 登记例外、收据改占位后，第二轮「P0/P1/P2 无」。

## 交付

| 文件 | 说明 |
|---|---|
| `src/codist/prd_revision.py` | 公开 `closed_milestones(root) -> set[str]`：只读验证过的账本 `milestone.closed`，取 `payload.milestone_id`，缺事件/坏账本空集，去重；`_closed_milestones` 的 `(set, error)` 保留给 `check_milestone` |
| `tests/test_closed_milestones.py` | 4 条：真仓库 M1、无事件（投影诱饵仍空集）、无账本、重复去重 |
| `dispatch/DRW-0003/declarations.md` | 21 键闭集不变；收口字段逐条落到既有声明键 |
| `dispatch/DRW-0003/T06/receipt.md` | 证据与残留风险 |

## 复核

- `unittest tests.test_closed_milestones` → 0（4）；`tests.test_declaration_model tests.test_ledger_schema` → 0（20）；
  `codist.prd_revision scan --root .` → 0；全量 919 tests OK。
- `closed_milestones(".")` = `{"M1"}`（seq 75 的 `milestone.closed`，digest `ea5c7ec5…`）。
- `DRW-0003` rev9（seq 81）例外加 `prd_revision.py:470`（owner=supervisor、due=DRW-0005）。

## 残留风险

1. `closed_milestones` 对“账本验证失败”返回空集（安全方向：当未收口），错误文本只在私有函数里。
2. `prd_revision.py` 470 行的例外到期 DRW-0005；拆分时要同时动 `check_milestone` 的读面。
