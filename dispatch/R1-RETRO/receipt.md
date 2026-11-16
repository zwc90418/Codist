# R1 收据

- 任务：补审字节绑定在「工作稿已升版」时改为按注册快照判定
- 状态：done（review-debt 目标）；全量套件 1 条既有 portability 残余见 `report.md` §6
- 时间：2026-11-17（Asia/Shanghai）
- 仓库根：`<repo>`

## 1. 证据命令

| 命令 | 退出 | 证据 |
|---|---|---|
| `py -m codist.review_debt check --root .` | **0** | `run/01-check-after.txt`、`run/02-check-after.json` |
| `py -m codist.review_debt list --root . --json` | 0 | `run/06-list-binding.json`（3 条 `superseded`） |
| `py -m unittest tests.test_review_debt tests.test_review_debt_retro -v` | **0** | `run/03-targeted-tests.out`（52 tests OK） |
| `py -m unittest tests.test_review_debt_retro.RetroDebtTest -v` | **0** | `run/04-unit-tests.out`（40 tests OK） |
| `py -m unittest discover -s tests -t .` | 1 | `run/09-post-change-full.out`（3004 tests / 1 failure，既有 portability） |
| `py -m codist.portability check --all` | 2 | `run/10-portability-check.txt`（仅 6 个既有 root `run/` 文件） |
| `py -m codist.plan --write --root .` / `--check` | 0 / 0 | `docs/PROGRESS.md` 已重生成且一致 |
| codex r1 | 0 | `codex-r1.md`：fail，`P0=0 P1=0 P2=3 P3=0` |
| codex r2 | 0 | `codex-r2.md`：pass，`P0=0 P1=0 P2=0 P3=0` |

## 2. 三条债务的最终绑定

| item | 图纸 / 版本 | `binding` | 结论 / 覆盖 |
|---|---|---|---|
| 20 | DRW-0018 rev3 | `superseded` | pass-with-notes；REQ-124/125/126、AC-149/150/151、T01–T03 |
| 23 | DRW-0020 rev1 | `superseded` | pass；7 REQ / 7 AC / T01–T06 |
| 24 | DRW-0021 rev1 | `superseded` | pass；6 REQ / 6 AC / T01–T06 |

汇总：`verified 10 / superseded 3 / unconsumed 0`，全部 25 条未清 0。

## 3. 过程中的数据修正

- 02:28 现场：items[23]/[24] 的 `artifact.hash`（`0d308b29…` / `a3a90d58…`）与账本/
  注册快照（`89312655…` / `b8846454…`）不符；worker 按判据 ① 保持 `unconsumed`。
  证据：`run/05-hash-proof.txt`。
- 02:31 督导侧修正 `reviews/REVIEW-DEBT.json` 两行；worker 未写 `reviews/`。
- 修正前在 `%TEMP%` 副本里只改这两行，已实测 `check` exit 0、3 条 superseded：
  `run/07-fixed-hashes-check.txt`、`run/08-fixed-list-binding.json`。

## 4. 改动文件

- `src/codist/review_debt.py`
- `tests/test_review_debt_retro.py`
- `docs/PROGRESS.md`（生成物，`codist.plan --write`）
- `dispatch/R1-RETRO/**`

## 5. 边界

- 未写 `prd/`、`arch/`、`drawings/`、`ledger/`；`reviews/` 的 1 处变化是督导侧修正。
- 未删任何旧测试；新增 13 条。
- 未 Git；`run/gates.log` 未由 worker 追加。
- 全量套件唯一失败是既有 root `run/` 文件的 portability 检查，不在本 worker 写权内，
  已在 `report.md` §6 给出两条可执行下一步。
