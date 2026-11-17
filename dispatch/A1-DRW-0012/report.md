STATUS: done

# A①-9 报告：DRW-0012（M3）rev2 — 修 6 条 findings、迁 `codist/drawing@7`、重钉上游、干跑、自评审

## 结论

- `drawings/DRW-0012.md` 已从 rev1（`@6`）迁到 **rev2（`codist/drawing@7`）**：
  `drawing_hash=a33906cb8554030930432533839159dbc152bd96fced01dbdf06cb01907b00e4`，
  md sha256=`4da3d3350d91e4285eb3275215f3e9440d580f5d3effa273342025ddef71dc5c`，`75964` 字节。
- 上游重钉：PRD `PRD-0001` **rev33**（`133accf1…c29a5`）、ARCH `ARCH-0001` **rev19**（`9377c816…cef2d`）。
- 6 条 findings（3 P1 + 2 P2 + 1 P3）逐条真修，没有删断言/删 case/删交付物/删 wiring 边。
- `check --stage list` = **0 finding**（`run/01-check-list.out`、`run/probe-2.json`）；
  `reviews/DRW-0012.rev2.review.json` 落盘后 `review check --type drawing --root .` 过。
- `--stage full` **只在 `%TEMP%` 副本**跑过：`pass`（`run/04-full-copy.out`）。
- 目标模块测试 216 条退出 0（`run/05-target-tests.out`）；`tests/`、`src/` 的 `git status` 为 0 变更。
- 自评审 2 轮，两轮 `pass-with-notes`、P0/P1/P2 全 0（`codex-r1.md` / `codex-r2.md`）。
- **没有注册、没有写账本、没有任何 Git 写操作**；`gates.log` 未创建/未追加（只许工具追加）。

## 关键数字

| 项 | rev1 | rev2 |
|---|---|---|
| schema | `@6` | `@7` |
| 任务 / 步骤 / 入口 | 6 / 19 / 5 | 6 / 19 / 5 |
| wiring | 21 | **23**（+W-22/W-23，两条不可达入口各补一条出边） |
| 交付物 | 26 | **29**（+3 条既有测试/夹具的覆盖项） |
| PRD / ARCH pin | rev17 / rev3 | **rev33 / rev19** |
| `check --stage list` | 0（`@6` 不判六条新规则） | **0**（118 → 0 逐批清零） |

## 交付与证据

- 图纸：`drawings/DRW-0012.md`（rev2）
- 干跑：`dispatch/DRW-0012/dry-run.md` 的 `## rev2 干跑`（19 步 + 23 条负例 + G-1…G-8）
- 评审记录：`reviews/DRW-0012.rev2.review.json`（`codist/review@2`，`pass-with-notes`）
- 证据目录：`dispatch/A1-DRW-0012/run/`（`01-check-list.out`、`02-review-check.out`、
  `04-full-copy.out`、`05-target-tests.out`、`probe-1.json`/`probe-2.json`、
  `dryrun/summary.json`、`dryrun/*.out`、`negatives/*.out`、`negatives/*.code.txt`、
  `dryrun/second-acceptance.out`、`workspace-scope.out`、`git-status*.out`）
- 评审留档：`dispatch/A1-DRW-0012/review-task-r1.md` + `codex-r1.md`、
  `review-task-r2.md` + `codex-r2.md`

逐条处置、批次计数、pin、干跑/缺口数字、未登记拒绝码与「没注册 / 没 Git / 没碰账本」的
显式声明见 `dispatch/A1-DRW-0012/receipt.md`。
