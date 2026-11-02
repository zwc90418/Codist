# 评审：DRW-0003 / T03

> 对象：收口拒绝面的码面判定（`drawings/DRW-0003.md` T03）。施工：DSH 子代理 `a1545a7c`。
> 评审：codex `gpt-6-astra` / high，`--sandbox read-only`，共四轮。

## 1. 结论

**能收。** 第一轮 2 条 P1 + 1 条 P2，第二轮 1 条 P1 + 1 条 P2，第三轮 1 条 P2，第四轮全清。

## 2. 逐轮问题与处置

| 轮 | 级别 | 问题 | 处置 |
|---|---|---|---|
| 1 | P1 | `codes.md` 把“找到事件就退 0”写绝对了；`confirm` 是先判缺口、后看事件，已收口后证据失败仍退 2 | 已改 `codes.md` §3.2(a)/§3.6 与 `receipt.md`：先判据、缺口退 2，全绿才幂等 0 |
| 1 | P1 | 拒绝缺 fix：plan/PRD 打图纸块 fix，账本码与 `E_USAGE` 不打印 fix | 已改 `closure._print_fix`：按上下文给 plan/PRD 文案、账本码查 `ledger_codes`、`E_USAGE` 带 fix；`E_LEDGER_BUSY` 用 closure 自己的“退 2 可重试”文案 |
| 1 | P2 | 坏 plan（`milestones: 1`）抛 `TypeError`/traceback | 已改 `_scope` 抛 `E_TYPE_MISMATCH`；新增 `test_bad_plan_milestones_type_is_an_input_error` |
| 2 | P1 | `_print_fix` 用了 `ledger_codes` 但没 import → `NameError` | 已补 import；新增 `test_print_fix_covers_ledger_codes` |
| 2 | P2 | `codes.md` 总表第 2 行仍漏“判据全绿”前提 | 已同步 |
| 3 | P2 | `E_LEDGER_BUSY` 复用账本文案“退出码 4”，与 closure 退 2 不符 | 已改 closure 专用文案（“closure 退 2，可重试”） |

## 3. 复核

- `closure.py` 行数 **585**、`closure_model.py` **418**，与 `DRW-0003` rev7（seq 79）的
  `ratchet_exceptions` 一致（owner=supervisor、due=DRW-0005）。
- `tests.test_drawing_codes_have_fix` 7/7；`tests.test_closure_idempotent` 11 条（含超时、坏 plan、
  账本码 fix）全绿；全量见 T04 前的总回归。
- 未新增错误码；`drawing_codes.py` / `docs/DRAWING-CODES.md` 未改。

## 4. 残留风险

1. `E_MILESTONE_NOT_READY` 一码两义（未收口 / 已冻结），靠 message 与入口区分；要拆码须在新图加。
2. 冻结门的实际行为归 T04；T03 只判码面，T04 落地后必须用 `tests/test_milestone_frozen.py` 实测。
