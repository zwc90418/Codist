# DRW-0014 干跑记录

> rev1 的干跑记录见 git 历史（`dispatch/DRW-0014/dry-run.md` 的旧版本）；
> 本文件保留 rev1 之后的 **rev2** 干跑与缺口处置，评审记录落盘后不再改写。

## rev2 干跑

- 图纸：`drawings/DRW-0014.md`，**rev2** / `codist/drawing@7`；`drawing_hash=fa9746bdd75e739c17872e668dba41e7211e5632e0dc869fe49a389107dd2833`（前 8 位 `fa9746bd`）；md sha256 `55e297855b4df34b72eed2a45cd1cdf1d91b4b59ac472d3a1bb279ee772ef267` / 124242 字节。
- 干跑口径：真实仓库只跑只读命令；`arch rebuild` 用 `--dry-run`；`plan`/`claims`/`flow`/`closure` 用 `dispatch/A1-DRW-0014/run/` 下的副本夹具。全量 `unittest discover` 不在本 worker 轮内，C-14 跑 17 条 AC 的目标模块。
- 步骤：**44/44** 全跑（rev1 42 步 + T08 新增 C-16/C-17），逐条命令输出在 `dispatch/A1-DRW-0014/run/dryrun/`；wiring 负例 **41/41** 实跑，输出在 `run/negatives/`。

### T01

| # | run | cmd | expect | exit | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m unittest tests.test_arch_confirmation` | 0 | **0** | OK | `run/dryrun/01-T01-C-01.out` |
| 2 | C-02 | `{python} -m unittest tests.test_arch_rollback` | 0 | **0** | OK | `run/dryrun/02-T01-C-02.out` |
| 3 | C-03 | `{python} -m unittest tests.test_arch_snapshot` | 0 | **0** | OK | `run/dryrun/03-T01-C-03.out` |
| 4 | C-04 | `{python} -m codist.arch rebuild --dry-run` | 0 | **0** | 固定提示词原文（占位） | `run/dryrun/04-T01-C-04.out` |
| 5 | C-05 | `{python} -m codist.arch check arch/ARCH-0001.rev19.md` | 0 | **0** |  | `run/dryrun/05-T01-C-05.out` |

### T02

| # | run | cmd | expect | exit | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 6 | C-01 | `{python} -m unittest tests.test_arch_selection` | 0 | **0** | OK | `run/dryrun/06-T02-C-01.out` |
| 7 | C-02 | `{python} -m unittest tests.test_arch_build_buy` | 0 | **0** | OK | `run/dryrun/07-T02-C-02.out` |
| 8 | C-03 | `{python} -m unittest tests.test_arch_layers_declared` | 0 | **0** | OK | `run/dryrun/08-T02-C-03.out` |
| 9 | C-04 | `{python} -m codist.arch check arch/ARCH-0001.rev19.md` | 0 | **0** | 固定提示词原文（占位） | `run/dryrun/09-T02-C-04.out` |

### T03

| # | run | cmd | expect | exit | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 10 | C-01 | `{python} -m unittest tests.test_milestone_arch_gate` | 0 | **0** | OK | `run/dryrun/10-T03-C-01.out` |
| 11 | C-02 | `{python} -m unittest tests.test_milestone_scale` | 0 | **0** | OK | `run/dryrun/11-T03-C-02.out` |
| 12 | C-03 | `{python} -m codist.milestones check` | 0 | **0** |  | `run/dryrun/12-T03-C-03.out` |
| 13 | C-04 | `{python} -m codist.plan --check --root dispatch/A1-DRW-0014/run/plan-fixture` | 0 | **0** | 固定提示词原文（占位） | `run/dryrun/13-T03-C-04.out` |

### T04

| # | run | cmd | expect | exit | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 14 | C-01 | `{python} -m unittest tests.test_arch_impact` | 0 | **0** | OK | `run/dryrun/14-T04-C-01.out` |
| 15 | C-02 | `{python} -m unittest tests.test_arch_impact_diff` | 0 | **0** | OK | `run/dryrun/15-T04-C-02.out` |
| 16 | C-03 | `{python} -m codist.impact status` | 0 | **0** | 授权 GRANT-M5C-M6-2026-11-12 task=M5C 收口与 M6 首派 scope={'drawings': ['DRW-0016'], 'milestone… | `run/dryrun/16-T04-C-03.out` |

### T05

| # | run | cmd | expect | exit | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 17 | C-01 | `{python} -m unittest tests.test_arch_impact_gate` | 0 | **0** | OK | `run/dryrun/17-T05-C-01.out` |
| 18 | C-02 | `{python} -m unittest tests.test_arch_unblock` | 0 | **0** | OK | `run/dryrun/18-T05-C-02.out` |
| 19 | C-03 | `{python} -m unittest tests.test_impact_matrix` | 0 | **0** | OK | `run/dryrun/19-T05-C-03.out` |
| 20 | C-04 | `{python} -m codist.impact status` | 0 | **0** | 固定提示词原文（占位） | `run/dryrun/20-T05-C-04.out` |

### T06

| # | run | cmd | expect | exit | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 21 | C-01 | `{python} -m unittest tests.test_artifact_review` | 0 | **0** | OK | `run/dryrun/21-T06-C-01.out` |
| 22 | C-02 | `{python} -m unittest tests.test_review_placeholder` | 0 | **0** | OK | `run/dryrun/22-T06-C-02.out` |
| 23 | C-03 | `{python} -m unittest tests.test_review_debt` | 0 | **0** | OK | `run/dryrun/23-T06-C-03.out` |
| 24 | C-04 | `{python} -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.j…` | 0 | **0** | 固定提示词原文（占位） | `run/dryrun/24-T06-C-04.out` |
| 25 | C-05 | `{python} -m codist.review_debt check` | 0 | **0** | 补审绑定：verified 2 条、superseded 11 条、unconsumed 0 条 | `run/dryrun/25-T06-C-05.out` |

### T07

| # | run | cmd | expect | exit | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 26 | C-01 | `{python} -m unittest tests.test_arch_schema_versions` | 0 | **0** | OK | `run/dryrun/26-T07-C-01.out` |
| 27 | C-02 | `{python} -m unittest tests.test_impact_matrix tests.test_prd_registration tests…` | 0 | **0** | OK | `run/dryrun/27-T07-C-02.out` |

### T08

| # | run | cmd | expect | exit | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 28 | C-01 | `{python} -m unittest tests.test_impact_matrix` | 0 | **0** | OK | `run/dryrun/28-T08-C-01.out` |
| 29 | C-02 | `{python} -m codist.arch check arch/ARCH-0001.rev19.md` | 0 | **0** |  | `run/dryrun/29-T08-C-02.out` |
| 30 | C-03 | `{python} -m codist.arch rebuild --dry-run` | 0 | **0** | dry-run arch/REGISTRY.json：17 个 revision，0 个孤儿快照（不删） | `run/dryrun/30-T08-C-03.out` |
| 31 | C-04 | `{python} -m codist.milestones check` | 0 | **0** | 固定提示词原文（占位） | `run/dryrun/31-T08-C-04.out` |
| 32 | C-05 | `{python} -m codist.plan --check --root dispatch/A1-DRW-0014/run/plan-fixture` | 0 | **0** | docs\PROGRESS.md 与派生结果一致 | `run/dryrun/32-T08-C-05.out` |
| 33 | C-06 | `{python} -m codist.impact status` | 0 | **0** | 授权 GRANT-M5C-M6-2026-11-12 task=M5C 收口与 M6 首派 scope={'drawings': ['DRW-0016'], 'milestone… | `run/dryrun/33-T08-C-06.out` |
| 34 | C-07 | `{python} -m codist.prd_revision scan` | 0 | **0** | DRW-0015 rev2 钉 PRD-0001 rev22（最新 rev33） milestone=M5 closure=milestone.closed changed=RE… | `run/dryrun/34-T08-C-07.out` |
| 35 | C-08 | `{python} -m unittest tests.test_claims_strict` | 0 | **0** | OK | `run/dryrun/35-T08-C-08.out` |
| 36 | C-09 | `{python} -m codist.sources check` | 0 | **0** | codist：全部章节都有判定 | `run/dryrun/36-T08-C-09.out` |
| 37 | C-10 | `{python} -m codist.ledger verify --full` | 0 | **0** |  | `run/dryrun/37-T08-C-10.out` |
| 38 | C-11 | `{python} -m codist.drawing check --stage list drawings/DRW-0014.md` | 0 | **2** | E_PLACEHOLDER_MISSING（评审记录落盘前，见 G-1） | `run/dryrun/38-T08-C-11.out` |
| 39 | C-12 | `{python} -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.j…` | 0 | **0** | 固定提示词原文（占位） | `run/dryrun/39-T08-C-12.out` |
| 40 | C-13 | `{python} -m codist.review_debt check` | 0 | **0** | 补审绑定：verified 2 条、superseded 11 条、unconsumed 0 条 | `run/dryrun/40-T08-C-13.out` |
| 41 | C-14 | `{python} -m unittest tests.test_artifact_review tests.test_milestone_arch_gate …` | 0 | **0** | OK | `run/dryrun/41-T08-C-14.out` |
| 42 | C-15 | `{python} -m codist.prd check prd/PRD-0001.md` | 0 | **0** | ] | `run/dryrun/42-T08-C-15.out` |
| 43 | C-16 | `{python} -m codist.flow dispatch --once --root dispatch/A1-DRW-0014/run/dispatc…` | 0 | **0** | dispatch D-FIXTURE-0001: duplicate(no-op) outcome=returned tier=- duration=0.016s | `run/dryrun/43-T08-C-16.out` |
| 44 | C-17 | `{python} -m codist.closure check --milestone M6 --root dispatch/A1-DRW-0014/run…` | 0 | **0** | 未收口（判据与事件无关） | `run/dryrun/44-T08-C-17.out` |

### wiring 负例（41/41）

| edge | negative cmd | expect | exit | error_code | 输出 |
|---|---|---|---|---|---|
| W-01 | `{python} -m unittest tests.test_arch_snapshot.SnapshotTest.test_missing_snapshot_…` | 0 | **0** | `E_ARCH_SNAPSHOT_MISSING` | `run/negatives/W-01.out` |
| W-02 | `{python} -m unittest tests.test_arch_confirmation.ConfirmationTest.test_missing_s…` | 0 | **0** | `E_ARCH_CONFIRMATION_MISSING` | `run/negatives/W-02.out` |
| W-03 | `{python} -m unittest tests.test_arch_impact.RecordShapeTest.test_level_is_a_close…` | 0 | **0** | `E_IMPACT_LEVEL` | `run/negatives/W-03.out` |
| W-04 | `{python} -m unittest tests.test_review_placeholder.PlaceholderShapeTest.test_miss…` | 0 | **0** | `E_PLACEHOLDER_SHAPE` | `run/negatives/W-04.out` |
| W-05 | `{python} -m unittest tests.test_review_debt.DebtShapeTest.test_drawing_must_be_co…` | 0 | **0** | `E_REVIEW_DEBT_COVERAGE` | `run/negatives/W-05.out` |
| W-06 | `{python} -m unittest tests.test_milestone_arch_gate.GateTest.test_unresolved_hold…` | 0 | **0** | `E_MS_ARCH_HOLD` | `run/negatives/W-06.out` |
| W-07 | `{python} -m codist.plan --check --root tests/fixtures/plan/bom` | 2 | **2** | `E_DOC_BOM` | `run/negatives/W-07.out` |
| W-08 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision-impact/bad` | 2 | **2** | `E_PRD_HASH_MISMATCH` | `run/negatives/W-08.out` |
| W-09 | `{python} -m codist.claims check --strict --bogus` | 2 | **2** | `E_USAGE` | `run/negatives/W-09.out` |
| W-10 | `{python} -m unittest tests.test_sources.CheckTest.test_silence_is_an_error` | 0 | **0** | `E_SRC_NO_DISPOSITION` | `run/negatives/W-10.out` |
| W-11 | `{python} -m codist.ledger verify --full --bogus` | 3 | **3** | `E_USAGE` | `run/negatives/W-11.out` |
| W-12 | `{python} -m codist.drawing check --stage list tests/fixtures/capability-trace/bad…` | 3 | **2** | `E_DELIVERABLE_NO_REQ` | `run/negatives/W-12.out` |
| W-13 | `{python} -m unittest tests.test_prd_checks.SemanticTest.test_req_without_ac` | 0 | **0** | `E_REQ_NO_AC` | `run/negatives/W-13.out` |
| W-14 | `{python} -m unittest tests.test_arch_confirmation.ConfirmationTest.test_bad_signe…` | 0 | **0** | `E_ARCH_CONFIRMATION_BY_INVALID` | `run/negatives/W-14.out` |
| W-15 | `{python} -m unittest tests.test_arch_snapshot.SnapshotTest.test_tampered_snapshot…` | 0 | **0** | `E_ARCH_SNAPSHOT_HASH` | `run/negatives/W-15.out` |
| W-16 | `{python} -m unittest tests.test_arch_layers_declared.DeclaredLayersTest.test_modu…` | 0 | **0** | `E_ARCH_LAYER_UNKNOWN` | `run/negatives/W-16.out` |
| W-17 | `{python} -m unittest tests.test_arch_layers_declared.DeclaredLayersTest.test_exte…` | 0 | **0** | `E_ARCH_LAYER_DEFINITION` | `run/negatives/W-17.out` |
| W-18 | `{python} -m unittest tests.test_arch_snapshot.SnapshotTest.test_snapshot_must_be_…` | 0 | **0** | `E_ARCH_SNAPSHOT_HASH` | `run/negatives/W-18.out` |
| W-19 | `{python} -m unittest tests.test_arch_selection.SelectionShapeTest.test_missing_po…` | 0 | **0** | `E_ARCH_TECH_MISSING` | `run/negatives/W-19.out` |
| W-20 | `{python} -m unittest tests.test_arch_layers_declared.DeclaredLayersTest.test_bad_…` | 0 | **0** | `E_ARCH_LAYER_ROLE` | `run/negatives/W-20.out` |
| W-21 | `{python} -m unittest tests.test_milestone_arch_gate.GateTest.test_stale_arch_is_r…` | 0 | **0** | `E_MS_ARCH_STALE` | `run/negatives/W-21.out` |
| W-22 | `{python} -m unittest tests.test_milestone_scale.ScaleCheckTest.test_derived_count…` | 0 | **0** | `E_MS_SCALE_MISMATCH` | `run/negatives/W-22.out` |
| W-23 | `{python} -m unittest tests.test_arch_impact.RecordShapeTest.test_missing_field_is…` | 0 | **0** | `E_IMPACT_SHAPE` | `run/negatives/W-23.out` |
| W-24 | `{python} -m unittest tests.test_arch_impact.RecordShapeTest.test_pair_must_match_…` | 0 | **0** | `E_IMPACT_SHAPE` | `run/negatives/W-24.out` |
| W-25 | `{python} -m unittest tests.test_impact_matrix.WiringTest.test_dispatch_minor_bloc…` | 0 | **0** | `E_IMPACT_HOLD` | `run/negatives/W-25.out` |
| W-26 | `{python} -m unittest tests.test_milestone_hold.ChannelOneTest.test_channel_one_is…` | 0 | **0** | `E_IMPACT_HOLD` | `run/negatives/W-26.out` |
| W-27 | `{python} -m unittest tests.test_review_placeholder.RegisterGateTest.test_neither_…` | 0 | **0** | `E_PLACEHOLDER_MISSING` | `run/negatives/W-27.out` |
| W-28 | `{python} -m unittest tests.test_review_placeholder.RegisterGateTest.test_stale_re…` | 0 | **0** | `E_REVIEW_RECORD_STALE` | `run/negatives/W-28.out` |
| W-29 | `{python} -m unittest tests.test_review_debt.DebtShapeTest.test_prd_and_arch_are_r…` | 0 | **0** | `E_REVIEW_DEBT_COVERAGE` | `run/negatives/W-29.out` |
| W-30 | `{python} -m unittest tests.test_sources.CheckTest.test_pending_is_still_silence` | 0 | **0** | `E_SRC_NO_DISPOSITION` | `run/negatives/W-30.out` |
| W-31 | `{python} -m codist.ledger verify --full --root tests/fixtures/tampered` | 2 | **2** | `E_SEGMENT_TAMPERED` | `run/negatives/W-31.out` |
| W-32 | `{python} -m unittest tests.test_arch_rollback.RollbackShapeTest.test_rollback_mus…` | 0 | **0** | `E_ARCH_ROLLBACK_SHAPE` | `run/negatives/W-32.out` |
| W-33 | `{python} -m codist.drawing check --stage list tests/fixtures/capability-trace/bad…` | 2 | **2** | `E_DELIVERABLE_NO_REQ` | `run/negatives/W-33.out` |
| W-34 | `{python} -m unittest tests.test_impact_matrix.WiringTest.test_drawing_check_runs_…` | 0 | **0** | `E_IMPACT_HOLD` | `run/negatives/W-34.out` |
| W-35 | `{python} -m codist.plan --check --root tests/fixtures/plan/bom` | 2 | **2** | `E_DOC_BOM` | `run/negatives/W-35.out` |
| W-36 | `{python} -m unittest tests.test_prd_revision_impact.FixtureScanTest.test_bad_fixt…` | 0 | **0** | `E_PRD_HASH_MISMATCH` | `run/negatives/W-36.out` |
| W-37 | `{python} -m unittest tests.test_arch_impact_gate.UpgradedDrawingTest.test_old_pin…` | 0 | **0** | `E_ARCH_STALE` | `run/negatives/W-37.out` |
| W-38 | `{python} -m codist.flow dispatch --once --root dispatch/A1-DRW-0014/run/dispatch-…` | 2 | **2** | `E_USAGE` | `run/negatives/W-38.out` |
| W-39 | `{python} -m unittest tests.test_impact_matrix.WiringTest.test_dispatch_request_is…` | 0 | **0** | `E_IMPACT_HOLD` | `run/negatives/W-39.out` |
| W-40 | `{python} -m codist.closure check --milestone M6 --root dispatch/A1-DRW-0014/run/c…` | 3 | **3** | `E_USAGE` | `run/negatives/W-40.out` |
| W-41 | `{python} -m unittest tests.test_milestone_hold.MainScenarioTest.test_minor_with_a…` | 0 | **0** | `E_IMPACT_HOLD` | `run/negatives/W-41.out` |

## 缺口

1. **G-1**：C-11 在评审记录落盘前必然报 `E_PLACEHOLDER_MISSING`（exit 2）
2. **G-2**：真实仓库 `plan --check` 在账本 seq273 后报 `E_PROGRESS_STALE`（exit 2）
3. **G-3**：真实仓库 `claims check --strict` 因 M7 条款漂移报 `E_CLAIM_SHAPE/STALE/REQ_NO_CLAIM`（exit 2）
4. **G-4**：`drawing_arch_pin.py` 不在 ARCH rev19 的 `modules[]`
5. **G-5**：全量 `unittest discover` 不在本 worker 轮内
6. **G-6**：F3 修正后新增 EP-14/EP-15 与 W-38…W-41，步数 42→44

## 处置

| # | 处置 |
|---|---|
| 1 | **G-1**：评审记录落盘后同一命令复跑 exit 0（`run/01-check-list.out`）；干跑保留落盘前 exit 2 作为顺序事实 |
| 2 | **G-2**：换等价命令 `plan --check --root dispatch/A1-DRW-0014/run/plan-fixture`（exit 0）；真实 `docs/PROGRESS.md` 由督导在注册轮 `plan --write` 后复跑 |
| 3 | **G-3**：换等价命令 `unittest tests.test_claims_strict`（exit 0）证明严判门；仓库级 claims 重判归 claims owner，本图不改 `reqdiscuss/` 与 `claims.json` |
| 4 | **G-4**：T05/D-02 用 `infrastructure{owner:T05}` 登记归宿，不伪造模块；ARCH 缺口记入回执 |
| 5 | **G-5**：C-14 改为 17 条 AC 的目标测试模块一次复跑（exit 0）；全量套件由督导在注册后跑 |
| 6 | **G-6**：C-16/C-17 两条入口走查已实跑（exit 0）；W-38…W-41 负例已实跑（见上表） |


## rev3 干跑索引

- 本节新增，以上 rev2 原文逐字保留。
- 逐步真实输出和实际退出码见 `dispatch/A1-DRW-0014-rev3/run/dryrun/summary.json`；逐边结果见同目录下 `negatives/summary.json`。两份摘要是结果权威。
- 评审及真实根计划状态见 `dispatch/A1-DRW-0014-rev3/report.md`，本索引不授予放行。
