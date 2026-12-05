# M9-R06：绿基线（把 3 个测试文件的"当前态期望"更新到 rev38/30 条债，7 红 → 0 红）

你是本仓施工 worker。这一轮**只改 3 个测试文件**，把全量套件从 7 红打到 0 红。
**不许碰** `src/`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`docs/`、`reqdiscuss/`，不 Git，不跑全量套件（督导跑）。

## 事实（督导已实测，可复核）

`F:\codist` 上 `py -X utf8 -m unittest discover -s tests -t . -q` → `Ran 3655 tests, FAILED (failures=7)`，日志 `dispatch/M9/fullsuite-pre-ack.log`。
7 红的根因只有两条（rev38 立项 `929e09b` 漏改期望 + rev38 用 `--by agent` 签且无 waiver）：

| # | 失败测试 | 根因 | 本轮的处置 |
|---|---|---|---|
| 1 | `test_artifact_review.PrdOperatorConfirmationTest.test_every_prd_revision_is_confirmed_by_the_operator` | rev38 是 `confirmed_by=agent`，测试只对 rev29/32/35/36/37 放行 | **你改**：加 rev38 分支，引用 waiver 文件（已存在，勿改内容） |
| 2 | `…test_current_prd_block_is_operator_signed` | 同上 | **你改**：同上 |
| 3 | `test_review_debt.ReviewDebtTest.test_real_debt_enumerates_every_drawing` | 期望 28 条，实际 30 条（rev38/rev32 各一条占位债） | **你改**：28 → 30 + 注释说明多出的两条是什么 |
| 4 | `test_review_debt_retro.RealRepositoryRetroGateTest.test_historical_records_are_consumed_under_the_reviewed_semantics` | 期望未清只有 `['DRW-0023','DRW-0024']`，实际 `['DRW-0023','DRW-0024','PRD-0001','ARCH-0001']` | **你改**：期望改成实际顺序 + 注释（已实测，直接用这个列表） |
| 5 | `test_m6_review.ReviewInput.test_c4` | `docs/plan.milestones.json` 的 `arch` pin 还是 rev29 | **已修**：督导已跑 `milestones.confirm`（seq 416），plan 的 arch pin 现为 rev32 |
| 6 | `test_scaffold_gate…test_registered_m2_is_read_only_and_deterministic` | rev38 之后没有 `milestones.confirmed` | **已修**：同上，`milestones.confirmed` seq 416 带 `prd_rev=38` 与当前 `plan_digest` |
| 7 | `test_t12fix2_write_isolation…test_m6_check_adds_no_prd_resigned_to_copy_ledger` | M6 收口 gap `AC-154/c4` 就是 `test_c4` | **已修**：随 5 自愈 |

> 5/6/7 督导已复跑见证：`py -X utf8 -m unittest tests.test_m6_review.ReviewInput.test_c4 tests.test_scaffold_gate tests.test_t12fix2_write_isolation` → **Ran 35 tests / OK（172.7s）**。
> 所以你只做 1–4；收尾时把 5/6/7 的三条命令再跑一遍并贴 `OK` 行，作为回归见证。

## 要做的事（只许改这三个文件）

1. `tests/test_artifact_review.py`
   - `test_every_prd_revision_is_confirmed_by_the_operator`（约 line 220–251）与
     `test_current_prd_block_is_operator_signed`（约 line 253–271）各加一个 `rev38` 分支，
     **照抄 rev37 分支的形状**（先 `assertTrue(waiver 文件存在)`，再断言 `confirmed_by == "agent"`）。
   - waiver 路径：`dispatch/M8/waivers/operator-signature-rev38.md`（我已写好，**只引用、不改**）。
   - 注释里写清：rev38 是前任督导在操作员 2026-11-24 显式授权下代签、账本 append-only 不追改；**rev39 起 `--by operator`**。
   - 严禁放宽成 `assertIn(confirmed_by, ("agent","operator"))` 或删掉断言。
2. `tests/test_review_debt.py`
   - `test_real_debt_enumerates_every_drawing`（约 line 50–60）：`28` → `30`，注释加一句
     "rev38 PRD 与 rev32 ARCH 各一条占位债（`reviews/PRD-0001.rev38.placeholder.json`、`reviews/ARCH-0001.rev32.placeholder.json`）"。
3. `tests/test_review_debt_retro.py`
   - `test_historical_records_are_consumed_under_the_reviewed_semantics`（约 line 1088–1102）：
     期望列表改成 `review_debt.outstanding(ROOT)` 的真实输出（先跑出来再写死），注释说明这两条是 M8C 立项占位债、`due=2026-12-31`。

## 验收命令（你跑，贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m unittest tests.test_artifact_review.PrdOperatorConfirmationTest -v
py -X utf8 -m unittest tests.test_review_debt -v
py -X utf8 -m unittest tests.test_review_debt_retro -v
py -X utf8 -m unittest tests.test_m6_review.ReviewInput.test_c4 -v
py -X utf8 -m unittest tests.test_t12fix2_write_isolation -v
py -X utf8 -m unittest tests.test_scaffold_gate -v
```

六条全绿才写 `report.md`（首行 `STATUS: done`）。

## 硬规矩

- 只改上面 3 个测试文件；其它一律不碰（`git status --porcelain` 应只有这 3 个 + 你的 dispatch 产物）。
- **不许**删测试、加 `skip`/`expectedFailure`、放宽断言、改 `tests/support.py` 里的 ROOT 或账本。
- **不许**动 `docs/plan.milestones.json` / `docs/MILESTONES.draft.md`（那是督导的 machine 动作，已由 `milestones.confirm` 负责）。
- 报告只能在验证命令真跑完之后写；`gates.log` 只许命令追加（人工补记带 `ANNOTATION`、不写精确时刻）。
- 卡住就写 `blocked.md`（`STATUS: blocked` + 卡点 + 贴输出），不要写 `report.md`。

## 产物

`dispatch/M9/R06-GREEN/{prompt.md（已由督导写）, receipt.md, report.md, gates.log}`，其中 `prompt.md` 只读。
