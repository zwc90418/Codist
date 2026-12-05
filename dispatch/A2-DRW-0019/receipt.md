# DRW-0019 rev5 施工收据

- 图纸：`drawings/DRW-0019.md` **rev5**（`codist/drawing@7`），`drawing_hash`
  `9deb2cf71b5fceed452bc1ea7c5e9a0d28b15dcb32cca132517376aae1bccebf`。
- 上游：PRD rev33 `133accf1…` / ARCH rev19 `9377c816…`。
- 评审：`dispatch/A2-DRW-0019/codex-r1.md`（P0=0 P1=1 P2=2 P3=0，changes-requested）
  → `codex-r2.md`（P0=0 P1=0 P2=0 P3=0，pass）。
- 记录：`reviews/DRW-0019.rev5.review.json`（`pass-with-notes`）。

## 改了哪些文件

| 文件 | 改动 | 依据 |
|---|---|---|
| `drawings/DRW-0019.md` | revision 4→5；PRD/ARCH pin；T02 +5 步、T03 +1 步；`expected` / `done_when` / `deliverables` / 正文 §4.1、§5、§6.3、§7、§8.1；confirmation | F1–F5 |
| `skills/codist-prd/SKILL.md` | 新增「提交与权限合同」（提交四件、督导签署、P2 接收、未裁决 argue、waive、type/worker_type） | F1 |
| `tests/test_review_channel.py` | `Reuse.test_c3_code_review_via_unified_entry`、`TickEvidence`、`Budget` | F2/F3/F5 |
| `tests/review_channel/probe.py` | 新增 `Probe.test_c2_single_round_wall_budget`（红合同） | F3 |
| `tests/test_skills_inventory.py` | `TEACHING_GROUPS` + `SkillTeaching` | F1 |
| `tests/fixtures/skills/teaching-missing/SKILL.md` | 缺 P2/waive 的反例夹具 | F1 |
| `dispatch/DRW-0019/dry-run.md` | 追加 `## rev5 干跑`（33 步 + 7 缺口） | 干跑 |
| `dispatch/A2-DRW-0019/*` | 评审任务、codex 原文、本报告/收据 | 评审 |
| `reviews/DRW-0019.rev5.review.json` | rev5 delta 评审记录 | 评审 |

## 证据命令

| # | 命令 | exit | 结果 |
|---|---|---|---|
| 01 | `py -m codist.drawing check --stage list drawings/DRW-0019.md` | 0 | `pass` |
| 02 | `py -m codist.review check --type drawing --root .` | 0 | `records=ok` |
| 03 | `py -m unittest tests.test_review_channel tests.test_skills_inventory` | 0 | `Ran 96 tests / OK` |
| 04 | `py -m unittest tests.review_channel.probe.Probe.test_c2_single_round_wall_budget` | 1 | 红合同按设计失败（5 组 > 1） |
| 05 | `%TEMP%` 副本：`py -m codist.drawing check --stage full drawings/DRW-0019.md` | 0 | `pass` |
| 06 | 真仓库全量 `unittest discover` | 1 | `Ran 3012 / failures=11`（9 条因 rev5 未注册 + PROGRESS 过期；2 条基线/已知红，见 report） |

## 冻结面核对

- `scope` / `milestone` / 任务 id / `entrypoints` / `wiring` 与 rev4 逐字相同；
  T01/T02/T03 的 `traces.req_refs`、`traces.ac_refs` 与 `must_not` 逐字相同。
- 只按 5 条 finding 新增/修改步骤与验收；red 步数 8→9，green 19→24。
- 未新增拒绝码；未改 `prd/`、`arch/`、`src/`、`ledger/`、其它图纸、`reviews/P2-DEBT.json`；
  未 Git、未注册、未写账本。

## 已知边界

1. F3 单轮 wall 上限只有红合同（C-12），实现/转绿归 T02 修复轮；worker 侧预算（3 次/90 分钟）
   顺延 M7 的 DRW-0020/DRW-0021。
2. T03 C-07 在注册前会因 `docs/PROGRESS.md` 过期退 2；本 worker 不改 `docs/`，督导注册后
   `plan --write` 再复验。
3. 本轮允许写的 skill 只有 `skills/codist-prd/SKILL.md`；review/supervisor 片同款措辞
   顺延 M7 的 skill 整理。
