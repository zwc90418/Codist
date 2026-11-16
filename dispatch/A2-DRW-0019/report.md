STATUS: done

# DRW-0019 rev5 施工报告（M6，修 5 条补审 finding + 重钉 PRD rev33 / ARCH rev19）

## 结论

- 图纸已改成 **rev5**（`codist/drawing@7`），钉 **PRD rev33 `133accf1…`** 与
  **ARCH rev19 `9377c816…`**；`drawing_hash` = `9deb2cf7…`。
- rev4 补审的 5 条 finding（F1 P1 / F2 P1 / F3 P1 / F4 P2 / F5 P2）逐条修完；
  只改图纸正文/验收、`skills/codist-prd/SKILL.md`、验收所需的 `tests/` 与夹具。
- 独立只读评审：**r1** `dispatch/A2-DRW-0019/codex-r1.md` = `changes-requested`，
  **P0=0 P1=1 P2=2 P3=0**；修后 **r2** `dispatch/A2-DRW-0019/codex-r2.md` =
  `pass`，**P0=0 P1=0 P2=0 P3=0**。
- 评审记录：`reviews/DRW-0019.rev5.review.json`（`codist/review@2`，`pass-with-notes`，
  `review check --type drawing --root .` = `records=ok`）。
- 未注册、未写账本、未 Git；真仓库只跑 `--stage list`，`--stage full` 在 `%TEMP%` 副本通过。

## 5 条 finding 的落点

| id | 修法 | 关键落点 |
|---|---|---|
| F1 | T03 增加教学内容对照与反例验收；修正 prd skill | `drawings/DRW-0019.md:1716`（T03 C-13）、`:331`（§7 教学内容）、`skills/codist-prd/SKILL.md:24`、`tests/test_skills_inventory.py:587`、`tests/fixtures/skills/teaching-missing/SKILL.md` |
| F2 | 改消费前置与验收，走统一入口 `--type code` | `drawings/DRW-0019.md:1261`（T02 C-09）、`:114`（§4.1）、`:279`（§7 修正）、`tests/test_review_channel.py:505` |
| F3 | 单轮/重试预算边界；wall 留红合同并顺延 M7 | `drawings/DRW-0019.md:1297`（C-12 红）、`:1309`（C-13 绿）、`:317`（§7）、`tests/review_channel/probe.py::test_c2_single_round_wall_budget`、`tests/test_review_channel.py:594` |
| F4 | W-03/W-04/W-05 CLI 拒绝测试进必跑证据 | `drawings/DRW-0019.md:1273`（C-10）、`:1377`（X-06） |
| F5 | tick 证据用独立副本、断言新增并验第二次幂等 | `drawings/DRW-0019.md:1285`（C-11）、`:1249`（C-08 说明）、`tests/test_review_channel.py:551` |

## 自检与证据

```text
py -m codist.drawing check --stage list drawings/DRW-0019.md   -> pass
py -m codist.review check --type drawing --root .              -> records=ok (exit 0)
（%TEMP% 副本）py -m codist.drawing check --stage full drawings/DRW-0019.md -> pass
py -m unittest tests.test_review_channel tests.test_skills_inventory -> Ran 96 tests / OK
py -m unittest tests.review_channel.probe.Probe.test_c2_single_round_wall_budget -> exit 1（红合同，按设计）
```

干跑：`dispatch/DRW-0019/dry-run.md` 的 `## rev5 干跑`，33 条步骤逐条 cmd/exit/摘要；
**9 条 red exit 1、23 条 green exit 0、1 条 green exit 2**。唯一不一致是 T03 C-07
`E_PROGRESS_STALE`（`docs/PROGRESS.md` 落后于派生结果，属仓库状态；本 worker 不限写
`docs/`，督导注册后跑一次 `plan --write` 再复验）。7 个缺口编号 `G-rev5-01…07`
逐条处置，含 F3 wall 红合同和 M7 交接条件。

全量套件（真仓库，未注册 rev5 的状态）：`Ran 3012 tests / FAILED (failures=11)`。
11 条中 9 条由「rev5 未注册 + docs/PROGRESS.md 过期」引起；在 `%TEMP%` 副本里先跑
`drawing check --stage full`（rev5 注册）再 `plan --write` 后复跑这 11 条，**9 条通过**。
剩余 2 条与本图无关或本身就是已知红：

1. `test_contract_e2e...test_first_line_matches_entrypoint`：期望 historical=6，
   实际 5（DRW-0019 没有 `drawing.closed`，rev4 时就是 5；基线期望问题）。
2. `test_t12fix2_write_isolation...test_m6_check_adds_no_prd_resigned_to_copy_ledger`：
   该测试文档自述“按验收口径保持红、不修改断言”；rev5 增 6 条步骤使 `task_evidence`
   从 71 变 77，仍按已知红哨兵处理，不改断言。

## 边界

- F3 的**单轮 wall 上限运行时拒绝**只登记为 C-12 红色合同（`expect_exit=1`），
  未在本图实现、也未声称通过；转绿归 T02 修复轮。worker 侧重试预算（3 次/90 分钟）
  顺延 M7 的 **DRW-0020 / DRW-0021**，交接条件写在图纸 §7。
- 本轮允许写的 skill 只有 `skills/codist-prd/SKILL.md`；评审片/督导片的同款措辞
  顺延 M7 的 skill 整理（见 `G-rev5-05`）。
- 没碰：其它图纸、`prd/`、`arch/`、`src/`、`ledger/`、`reviews/P2-DEBT.json`；
  没 Git；没写账本；没注册。

## 评审轮次

| 轮 | 文件 | 结论 | 计数 |
|---|---|---|---|
| r1 | `dispatch/A2-DRW-0019/codex-r1.md` | changes-requested | P0=0 P1=1 P2=2 P3=0 |
| r2 | `dispatch/A2-DRW-0019/codex-r2.md` | pass | P0=0 P1=0 P2=0 P3=0 |
