# 派工记录：DRW-0002 / T04

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0002.md` **rev14**（`953991a6…`，seq 60） |
| 任务 | **T04**「字段认领与注册前八问」（`depends_on: [T01]`） |
| 任务书 | `dispatch/DRW-0002/T04/prompt.md` |
| DSH 会话 | `session-a18e09a3-b1a6-4dc3-bdaa-3ee35a9d530c` |
| 派工时刻 | 2026-10-24 19:12 +08（`11:12Z`） |
| 基线 | 派工时 HEAD（worker 自记） |
| 前置 | T01/T02/T03 + T-R1 全绿（560 tests） |

## 范围

- 交付 D-01…D-04；C-01…C-04；`scope_drift` 自审。
- 允许写：新建 `src/codist/checklist.py`、`tests/test_contract_checklist.py`、两份夹具、`dispatch/M1/manual.jsonl`。
- 禁止：`drawing.py`、`declarations.py`、`ownership.py`、`decision.py`、共享夹具、`prd/**`、`reqdiscuss/**`、`drawings/**`、`ledger/**`。

## 六条硬约束

1. 检查器签名 `check(block, findings, root)`（T-R1 定）。
2. `checklist` **只有声明了才判**：本图只有 T04 带 `declarations.checklist`；要求"每任务必有八问"会让 C-02 立刻红。
3. `drawing check drawings/DRW-0001.md` 必须仍然 `pass`（`@1`、整图无 checklist）。
4. 码名以 `docs/DRAWING-CODES.md` 为准。
5. `manual.jsonl` 只建形状（12 条、`status=open`、`by/at/evidence` 空），不许替督导填判定。
6. 收据必须含 `scope_drift` 自审（基线=开工 HEAD）。

## 明确不许做

- 不许给八问私自加第九问（AC-79 的"没有记录"判据归 rev15，见 inventory #27）。
- 不许改 `drawings/**` 让本图过。

## 派工后

1. 收 `T04/receipt.md` 与报告 → 督导复跑门禁 + `scope_drift` 复核。
2. **派 codex 通道做整体审查**（第 3 轮：T01–T04 + 修正轮）。
3. 评审结论与督导复核合并，给出未决/风险处置，再决定是否进 T05。
