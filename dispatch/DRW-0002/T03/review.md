# T03 复核：裁决留痕（五段记录）

> 对象：`dispatch/DRW-0002/T03`（合同 rev14，seq 60）；基线 `65859bb`（派工时 HEAD）。
> **结论：通过。** 但整体审查（codex 通道）在这段里又挖出两条（F4/F5），已在 T-R1 修好并复核。

## 1. 独立复跑

| 项 | 结果 |
|---|---|
| `unittest discover` | 545 OK（T02 收尾 523 → +22），0 skip |
| `drawing check` DRW-0002 / DRW-0001 | pass / pass（0001 是 `@1`、0 条记录，不因"没有记录"判红） |
| `--stage list` | pass，且不写盘 |
| `plan --check` / `ledger` | 0 / 0（事件 60 → 60，+0） |
| `scope_drift` 自审（`65859bb..HEAD`） | **0 条**，4 个新文件全在授权内 |
| 变异测试（我自己改块） | 删段 / 置空 / `status` 越界 / `owner` 越界 / `options` 复写 `decision` / 同 id 复用 / 同 gap 换 id / 悬空引用 —— 8 条全按预期报码；把 `DEC-17`（未被引用）改成 `proposed` → `E_DECISION_MISSING` ✓ |

## 2. 它报的两条

| 事项 | 我的裁决 |
|---|---|
| `E_DECISION_MISSING` 口径是施工解读（引用悬空、`proposed` 无人指到） | 接受为临时口径。AC-79 的「没有记录时注册被拒」在 `@2` 图上仍无判据 → 交给 **T04 的注册前八问**兜住，rev15 定稿（G-26） |
| `check_supersession` 未接线 | 成立，就是 F5；已在 T-R1 接线并验证 |

## 3. 整体审查挖出的两条（已在 T-R1 修）

| # | 现象 | 修后 |
|---|---|---|
| F4 | `decisions: [1] / [None] / ['not a record']` 静默通过 | `E_DECISION_INCOMPLETE` |
| F5 | 改写 `decision` 段只走 `check` 抓不到 | `E_DECISION_REOPENED`（读上一版产物比对） |

详见 `dispatch/DRW-0002/T-R1/review.md`。
