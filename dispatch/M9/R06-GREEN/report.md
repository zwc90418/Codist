STATUS: done

# M9-R06 完工报告：绿基线（3 个测试文件更新到 rev38 / 30 条债）

## 变更摘要

仅修改合同指定的 3 个测试文件，未删除任何测试或放宽断言：

1. `tests/test_artifact_review.py`（`L243-L247`、`L274-L278`）：
   - 在 `PrdOperatorConfirmationTest.test_every_prd_revision_is_confirmed_by_the_operator` 与 `test_current_prd_block_is_operator_signed` 中各新增 `rev38` 豁免分支，照抄 `rev37` 形状：先断言 `dispatch/M8/waivers/operator-signature-rev38.md` 存在，再严格断言 `confirmed_by == "agent"` / `confirmation.get("by") == "agent"`。
   - 注释写明：rev38 是前任督导在操作员 2026-11-24 显式授权下代签、账本 append-only 不追改（seq 414）；rev39 起 `--by operator`。
2. `tests/test_review_debt.py`（`L55-L68`）：
   - `RealRepositoryDebtTest.test_real_debt_enumerates_every_drawing` 的总条数断言 `28` → `30`，未清列表期望同步补上 `("PRD-0001", 38, "placeholder")` 与 `("ARCH-0001", 32, "placeholder")`。
   - 注释说明新增两条为 rev38 PRD 与 rev32 ARCH 占位债（`reviews/PRD-0001.rev38.placeholder.json`、`reviews/ARCH-0001.rev32.placeholder.json`）。
3. `tests/test_review_debt_retro.py`（`L1098-L1103`）：
   - `RealRepositoryRetroGateTest.test_historical_records_are_consumed_under_the_reviewed_semantics` 按 `review_debt.outstanding(ROOT)` 实测顺序更新为 `["DRW-0023", "DRW-0024", "PRD-0001", "ARCH-0001"]`，注释说明新增两条为 M8C 立项占位债、`due=2026-12-31`。

## 验收结果（6/6 全绿）

| # | 测试目标 | 结果 | 退出码 | 日志 |
|---|---|---|---:|---|
| 1 | `tests.test_artifact_review.PrdOperatorConfirmationTest` | `Ran 2 tests in 0.021s` — `OK` | `0` | `dispatch/M9/R06-GREEN/run/01-artifact-review.out` |
| 2 | `tests.test_review_debt` | `Ran 11 tests in 0.532s` — `OK` | `0` | `dispatch/M9/R06-GREEN/run/02-review-debt.out` |
| 3 | `tests.test_review_debt_retro` | `Ran 41 tests in 4.110s` — `OK` | `0` | `dispatch/M9/R06-GREEN/run/03-review-debt-retro.out` |
| 4 | `tests.test_m6_review.ReviewInput.test_c4`（回归见证） | `Ran 1 test in 0.395s` — `OK` | `0` | `dispatch/M9/R06-GREEN/run/04-m6-review-c4.out` |
| 5 | `tests.test_t12fix2_write_isolation`（回归见证） | `Ran 26 tests in 173.383s` — `OK` | `0` | `dispatch/M9/R06-GREEN/run/05-t12fix2-write-isolation.out` |
| 6 | `tests.test_scaffold_gate`（回归见证） | `Ran 8 tests in 0.975s` — `OK` | `0` | `dispatch/M9/R06-GREEN/run/06-scaffold-gate.out` |

## 纪律核对

- **未触碰禁区**：未改动 `src/`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`docs/`、`reqdiscuss/`、`tests/support.py`、`dispatch/M8/waivers/operator-signature-rev38.md`、`dispatch/M9/R06-GREEN/prompt.md`。
- **未执行 Git 写操作**；**未跑全量套件**（留给督导复跑）。
- **`gates.log`**：仅由测试执行命令自动追加 6 行并带原始输出 SHA-256，未手工编辑；详细收据见 `dispatch/M9/R06-GREEN/receipt.md`。
