# M9-R06 绿基线验收收据

- 工作区：`F:\codist`
- 本轮写集（严格限于 3 个测试文件 + 本任务回执目录，未做任何 Git 写操作，未跑全量套件）：
  - 修改测试：`tests/test_artifact_review.py`、`tests/test_review_debt.py`、`tests/test_review_debt_retro.py`
  - 本任务产物：`dispatch/M9/R06-GREEN/{gates.log, receipt.md, report.md, run/01-artifact-review.out .. 06-scaffold-gate.out}`
  - 只读未动：`dispatch/M9/R06-GREEN/prompt.md`、`dispatch/M8/waivers/operator-signature-rev38.md`、`src/`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`docs/`、`reqdiscuss/`、`tests/support.py`

## 1. 改动定位（`file:line`）

1. `tests/test_artifact_review.py`
   - `PrdOperatorConfirmationTest.test_every_prd_revision_is_confirmed_by_the_operator`（`L243-L247`）：新增 `elif revision == 38:` 分支，先断言 `dispatch/M8/waivers/operator-signature-rev38.md` 存在，再严格断言 `payload.get("confirmed_by") == "agent"`；注释写明 rev38 系前任督导在操作员 2026-11-24 显式授权下代签、账本 append-only 不追改（seq 414）、rev39 起 `--by operator`。
   - `PrdOperatorConfirmationTest.test_current_prd_block_is_operator_signed`（`L274-L278`）：同上新增 `elif block.get("revision") == 38:` 分支，先断言 waiver 文件存在，再严格断言 `confirmation.get("by") == "agent"`。
2. `tests/test_review_debt.py`
   - `RealRepositoryDebtTest.test_real_debt_enumerates_every_drawing`（`L55-L68`）：总条数期望 `28` → `30`；未清列表 `review_debt.outstanding(ROOT)` 期望更新为 `[("DRW-0023", 9, "placeholder"), ("DRW-0024", 1, "placeholder"), ("PRD-0001", 38, "placeholder"), ("ARCH-0001", 32, "placeholder")]`；注释补写 rev38 PRD 与 rev32 ARCH 各一条占位债（`reviews/PRD-0001.rev38.placeholder.json`、`reviews/ARCH-0001.rev32.placeholder.json`）。
3. `tests/test_review_debt_retro.py`
   - `RealRepositoryRetroGateTest.test_historical_records_are_consumed_under_the_reviewed_semantics`（`L1098-L1103`）：按 `review_debt.outstanding(ROOT)` 实测顺序将期望列表更新为 `["DRW-0023", "DRW-0024", "PRD-0001", "ARCH-0001"]`，注释说明新增两条为 M8C 立项占位债、`due=2026-12-31`。

## 2. 实测 `review_debt` 当前态输出（改前复核）

命令：
```powershell
$env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -c "from pathlib import Path; from codist import review_debt; r = Path('F:/codist'); rows = review_debt.rows(r); out = review_debt.outstanding(r); print('len(rows)=', len(rows)); print('outstanding=', [(x['artifact']['id'], x['artifact']['rev'], x['status'], x.get('due')) for x in out])"
```

关键结果：
- `len(rows)= 30`
- `outstanding` 顺序与字段：
  - `('DRW-0023', 9, 'placeholder', '2026-12-31')`
  - `('DRW-0024', 1, 'placeholder', '2026-12-31')`
  - `('PRD-0001', 38, 'placeholder', '2026-12-31')`
  - `('ARCH-0001', 32, 'placeholder', '2026-12-31')`

## 3. 六条验收命令真实输出与日志索引

环境：`cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"`。
全部 6 条命令由命令脚本顺序执行、原始输出落盘到 `dispatch/M9/R06-GREEN/run/01-*.out`..`06-*.out` 并由脚本直接追加至 `dispatch/M9/R06-GREEN/gates.log`（无手工改写）。

| # | 命令 | 退出码 | 实测摘要 | 原始输出 & SHA-256 |
|---|---|---:|---|---|
| 1 | `py -X utf8 -m unittest tests.test_artifact_review.PrdOperatorConfirmationTest -v` | `0` | `Ran 2 tests in 0.021s` / `OK` | `run/01-artifact-review.out` (`6bc98d3a8659fee19b6a3c7ed74bbcb4d1f656c6404eb8fdb29cdebd9eb5d57f`) |
| 2 | `py -X utf8 -m unittest tests.test_review_debt -v` | `0` | `Ran 11 tests in 0.532s` / `OK` | `run/02-review-debt.out` (`85c9fdf1d944b84d4ecb2cb3a95b85f5acb36e764eed382e542776e2e65fe465`) |
| 3 | `py -X utf8 -m unittest tests.test_review_debt_retro -v` | `0` | `Ran 41 tests in 4.110s` / `OK` | `run/03-review-debt-retro.out` (`352279546a504bd143ab83135f72dad06256acaa1b02853a68131924852772df`) |
| 4 | `py -X utf8 -m unittest tests.test_m6_review.ReviewInput.test_c4 -v` | `0` | `Ran 1 test in 0.395s` / `OK` | `run/04-m6-review-c4.out` (`7345909efe5368010cb57723163dc629d9820d0d58c7de5f4c4b5a3177c43a4b`) |
| 5 | `py -X utf8 -m unittest tests.test_t12fix2_write_isolation -v` | `0` | `Ran 26 tests in 173.383s` / `OK` | `run/05-t12fix2-write-isolation.out` (`c42146d87f28114a694ea634f7a5db9d0b9753a7d753f424019c593c1ef8c075`) |
| 6 | `py -X utf8 -m unittest tests.test_scaffold_gate -v` | `0` | `Ran 8 tests in 0.975s` / `OK` | `run/06-scaffold-gate.out` (`ab7788d9bd2f8c977ca0b1c204ca63deaf2389e0bcb411e0a11baf85a4a776fc`) |

## 4. `git status --porcelain`（受限范围核对）

```text
 M docs/plan.milestones.json          (开工前督导已改，本轮未碰)
 M ledger/current.jsonl               (开工前督导已改，本轮未碰)
 M reqdiscuss/codist/claims.json      (开工前既有改动，本轮未碰)
 M tests/test_artifact_review.py      (本轮修改)
 M tests/test_review_debt.py          (本轮修改)
 M tests/test_review_debt_retro.py    (本轮修改)
?? dispatch/M8/waivers/operator-signature-rev38.md  (开工前督导已落，本轮只读未改)
?? dispatch/M9/R06-GREEN/             (本轮产物)
?? reviews/MILESTONES.rev28.placeholder.json        (开工前已有，本轮未碰)
?? tests/test_claims_migrate.py       (开工前已有，本轮未碰)
```
