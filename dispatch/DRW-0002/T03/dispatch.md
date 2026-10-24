# 派工记录：DRW-0002 / T03

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0002.md` **rev14** |
| drawing_hash | `953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12` |
| 账本 | `drawing.validated` **seq 60** |
| 任务 | **T03**「裁决留痕：五段记录」（`depends_on: [T01]`） |
| 任务书 | `dispatch/DRW-0002/T03/prompt.md` |
| DSH 会话 | `session-7052af05-c62f-4557-863b-3d54adeb40cb` |
| 派工时刻 | 2026-10-24 18:52 +08（`10:52Z`） |
| 派工依据 | T01/T02 复核通过（`T01/review.md`、`T02/review.md`）；rev14 冻结 |
| 基线 | 派工时 HEAD（worker 自记，写进收据） |

## 范围（只做这些）

- 交付 D-01…D-03；C-01…C-04 全部真跑并留收据；另加 `scope_drift` 自审。
- 允许写：新建 `src/codist/decision.py`、`tests/test_decision_record.py`、夹具 `tests/fixtures/declarations/decision-incomplete.md`。
- 禁止：`drawing.py`、`tests/test_check_registry.py`、共享夹具、`prd/**`、`reqdiscuss/**`、`drawings/**`、`ledger/**`。

## 五条硬约束

1. `drawing check drawings/DRW-0001.md` 必须仍然 `pass`（0001 是 `@1`、0 条记录）。
2. `drawing check drawings/DRW-0002.md` 必须仍然 `pass`，且复跑**不新增账本事件**。
3. `--stage list` 退出 0、不写盘、不跑注册门禁。
4. 码名与 fix 以 `docs/DRAWING-CODES.md` 为准。
5. 收据必须含 `scope_drift` 自审（基线 = 派工时 HEAD）。

## 派工后的验收

1. 收 `T03/receipt.md` 与最终报告。
2. 督导复跑全部门禁 + 对 T03 diff 的 `scope_drift` 复核。
3. **派 codex 通道做整体审查**（T01–T03 一并看），评审回来后与督导复核合并出未决/风险处置。
4. 通过则进 T04。
