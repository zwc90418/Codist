# DRW-0022 rev1 未注册草稿干跑记录（T0-FIX 只读执行）

- 图纸：`drawings/DRW-0022.md` **rev1**（未注册草稿），`drawing_hash` 前 8 位 `f222293b`
  （全值 `f222293b1fb657e7c39dfc81a24ad00fa08fee01adb40712f46666fdc195f48d`）
- 干跑 at：`2026-11-22T01:12:00+08:00`（`Asia/Shanghai`）
- 三轴：`artifact_kind=drawing` / `stage=已出图未开工` / `runner=只读`
- 评审口径：`review=not_applicable`（不写 `reviews/`、不跑 codex、不写账本、不写 registry）
- 账本基线：`ledger/current.jsonl` 共 296 条，末条 `seq=296 milestone.closed M7`；`DRW-0022` 尚未注册、未激活（干跑豁免激活与 current 任务前置，REQ-144）。

## 任务边界与判据映射

| 任务 | 认领 / 回归锚 | 判据入口 | 当前仓库事实（T0-FIX 草稿期） | 预期（施工前） |
|---|---|---|---|---|
| T01 | REQ-156、REQ-157 / AC-182、AC-183 | `tests.test_gate_decoupling.DebtDue`、`LegacyAndPlanned` | `src/codist/debt_due.py` 与 `tests/test_gate_decoupling.py` 尚未创建；`arch_register`/`arch_clock` 已补入 `modules`/`handover`/`authority_of`；`docs/DRAWING-CODES.md`/`tests/test_code_capability_trace.py` 已写 `owners` + `writes`/`modified`，`docs/capability-baseline.json` 已写 `writes` | red 步退 1、green 步施工前退 1 |
| T02 | REQ-154 / AC-180 | `tests.test_slice_digest.SliceDigest`、`tests.test_slice_digest_backfill.SliceDigestBackfill` | `src/codist/slice_digest.py`、`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py` 与 `tests/fixtures/slice-digest/history-golden.json` 尚未创建；`review_checks`/`arch_evidence` 已补入 `modules`/`handover`/`authority_of`，`docs/capability-baseline.json` 已写 `writes` | red 步退 1、green 步施工前退 1 |
| T03 | REQ-153 / AC-179 | `tests.test_impact_cone.ImpactCone`、`codist.impact_cone check --pair PRD-0001.rev35__ARCH-0001.rev26`、`codist.impact_cone check` | `impact_points.py` / `impact_cone_inputs.py` / `impact_cone.py` 与 `tests/test_impact_cone.py` 尚未创建；`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 现为 `@1` 且已写入 T03 `declarations.writes`，待 T03 原地升 `@2` 并独立跑 `check --pair` | red 步退 1、green 步施工前退 1 |
| T04 | REQ-155、REQ-153 / AC-179（回归锚） | `tests.test_alignment_flow.AlignmentFlow`、`tests.test_impact_cone.ImpactCone` | `src/codist/alignment.py` 与 `tests/test_alignment_flow.py` 尚未创建；`drawing_codes`/`drawing_schema`/`closure`/`arch_impact` 已按先后序补齐 `authority_of` 与 `handover`，`docs/capability-baseline.json` 已写 `writes` | red 步退 1、green 步施工前退 1 |
| T05 | REQ-155 / AC-181（整条 c1…c6） | `tests.test_gate_liveness.GateLiveness`、`tests.test_six_ac_tightening_e2e.SixAcTighteningE2E` | `tests/gate_remedies.py`、`tests/fixtures/emitted-codes.json`、`tests/test_gate_liveness.py`、`tests/test_six_ac_tightening_e2e.py` 尚未创建；均已声明 `created` | red 步退 1、green 步施工前退 1 |
| T06 | 集成回归（全量 REQ-153…157 / AC-179…183） | EP-01..EP-20 + 12 道终验（`C-10..C-23` 共 14 条命令） | `forbidden` 已放行 T06 独立产出 `arch/ARCH-0001.rev27.md` 与 `dispatch/DRW-0022/T06/ratchet-diff.md`；`skills/**`/`docs/WORKER.md`/`docs/TODO.md` 已写入 T06 `writes`；`docs/teaching/M7B.json` 复用 RUN10B + `M7B-NO-COLDSTART` | T01–T05 落地后由 T06 转正并逐道过 12 道终验 |

## 缺口

1. 缺口 1：上游三件制品（`PRD-0001 rev35`、`ARCH-0001 rev26`、`M7B` 里程碑计划）当前均为 T0 草稿，尚未经督导签署与官方 CLI 注册，因此 `drawing check` 会报 `E_PRD_HASH_MISMATCH`、`E_ARCH_PIN_UNKNOWN`、`E_MILESTONE_UNKNOWN` 与 `E_PREREQUISITE_UNKNOWN`。（处置：已落点督导 T0 注册流水线 —— 督导按序执行 `prd register` → `arch register` → `milestones confirm`（含评审记录门）→ `plan --write` 后四类上游前置即消解。）
2. 缺口 2：升至 `PRD rev35` / `ARCH rev26` 后，`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 的真实 `affected.modules` 与本图相交 14 模块（含 6 个新增 `planned` 模块），会触发 `E_IMPACT_HOLD`。（处置：已落点操作员授权 grant —— 不删缩真实 `affected`，由督导核验 `arch/grants/GRANT-M7B-T0-T01-2026-11-22.json` 至 `GRANT-M7B-T0-T06-2026-11-22.json` 放行 `DRW-0022` 注册与 `T01`–`T06` 派工；待 T03 落 `@2`、T04 落 `alignment` 后复核/撤销。）
3. 缺口 3：`DRW-0022` 已将跨图模块 `arch_clock`、`arch_evidence`、`arch_register`（原属主 `DRW-0008`）与 `review_checks`（原属主 `DRW-0016`）补齐进 `architecture.modules[]`/`handover[]`/`authority_of`，因原图尚未写对应 `handover` 条目，`drawing check` 诚实报 4 条 `E_OWNER_DUPLICATE`。（处置：阻塞项，待督导在注册 `DRW-0022` 前于 `DRW-0008`/`DRW-0016` 补齐合法移交条目。）
4. 缺口 4：`DRW-0022 rev1` 尚未经过 `astra` 独立评审且无 `reviews/DRW-0022.rev1.review.json`，`drawing check` 会报 `E_PLACEHOLDER_MISSING` 与 `E_CONFIRMATION_MISSING`。（处置：已落点督导 T0 评审与签字 —— 由督导在注册前跑 `astra` 只读评审落盘、补 `confirmation` 并执行 `python -m codist.drawing check drawings/DRW-0022.md --stage full`。）
5. 缺口 5：6 个 `planned` 生产模块（`debt_due` / `slice_digest` / `impact_points` / `alignment` / `impact_cone_inputs` / `impact_cone`）与 10 个测试侧路径当前在工作树中不存在。（处置：顺延到 T01–T05 各自 `deliverables` 与 `declarations.created`；默认严格门 `E_AC_UNREACHABLE` 为 0。）
6. 缺口 6：8 个 M7B 新错误码（`E_DEBT_DUE_BINDS_REV`、`E_LEGACY_TASK_MODIFIED`、`W_ARCH_PLANNED_MATERIALIZED`、`W_ARCH_PRD_BEHIND_CLEAN`、`E_IMPACT_CONE_MISMATCH`、`E_IMPACT_CONE_UNANSWERED`、`E_ALIGNMENT_REQUIRED`、`E_ALIGN_RETIRE_REQUIRED`）当前尚未进入代码码表。（处置：已移除所有“未来新码→当前码”代绑；`wiring[].negative` 均绑定真实触发该既有码的独立负例，8 个未来新码保留在对应 AC 与任务判据中，待 T01–T04 登记后再可复核绑定。）
7. 缺口 7：`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 在 T0 阶段保持 `codist/impact@1`。（处置：已落点 T03 第 1 步 `declarations.writes` 合法写权，并将 `codist.impact_cone check --pair PRD-0001.rev35__ARCH-0001.rev26` 写成 T03 独立步骤 `C-03`。）

## 缺口处置表

| # | 处置 | 证据/去向 |
|---|---|---|
| 1 | 已落点督导 T0 顺序注册（PRD rev35 → ARCH rev26 → Milestones M7B → plan --write） | `prd/REGISTRY.json` 现最新 rev34；`arch/REGISTRY.json` 现最新 rev25；`docs/plan.milestones.json` 尚无 M7B |
| 2 | 已落点督导核验 `arch/grants/GRANT-M7B-T0-T01..T06-2026-11-22.json` | 6 份 grant 文件已存在；待 T03 落 `@2`、T04 落 `alignment` 后复核/撤销 |
| 3 | 阻塞：待督导在注册前补齐 `DRW-0008`（3 模块）与 `DRW-0016`（1 模块）移交 | `dispatch/M7B/T0/run/07-drawing-check.out` 实测 4 条 `E_OWNER_DUPLICATE` |
| 4 | 已落点督导 T0 `astra` 只读评审、`confirmation` 签字与 `--stage full` 注册 | T0-FIX 禁写 `reviews/**` 且不得代签 `confirmation` |
| 5 | 顺延 T01–T05 按合同创建；10 个测试侧路径已列全 | 默认严格门 `E_AC_UNREACHABLE = 0` |
| 6 | 已逐条移除代绑；既有码均由真实独立负例触发，未来新码留待 T01–T04 登记 | `drawings/DRW-0022.md` W-01..W-43，0 条 `E_WIRING_NEGATIVE_CODE_UNKNOWN` / `W_WIRING_NEGATIVE_REUSED` |
| 7 | 已落点 T03 `declarations.writes` 与独立步骤 `C-03`（`--pair`） | `drawings/DRW-0022.md` T03 `C-03`、`X-02`、`declarations.writes` |


## rev2 修订干跑记录（2026-11-22，M7B-CLOSE-D）

- 图纸：`drawings/DRW-0022.md` **rev2**，`drawing_hash` 前 8 位 `3a16d9e5`
  （全值 `3a16d9e558009687b6b8c2fe8913085160e59500268ba425cfe77ee17f517ed9`）
- 修订范围：仅将 T06/C-19（及 X-06 描述）从同根自指命令 `codist.closure check --milestone M7B` 改为非自指收口门单测 `tests.test_gate_decoupling.DebtDue.test_c3`，并同步 `architecture.arch` pin 至已注册的 `ARCH-0001 rev28`（六模块均已转 `existing`，`4f597d58...`）；其余任务、scope、forbidden、deliverables、wiring、handover 一律不变。

8. 缺口 8（M7B-CLOSE-D）：rev1 的 T06/C-19 把同根 `codist.closure check --milestone M7B` 写入 `done_when.evidence`，被 `closure.py` 自指保护判为 `self_skipped` 缺口。

| # | 处置 | 证据/去向 |
|---|---|---|
| 8 | 已修订为非自指收口门证据 `tests.test_gate_decoupling.DebtDue.test_c3`（在 T01 `declarations.created` 覆盖内，过 `machine_cmd_verdict` 且无 `self_skipped`）；M7B 本体 `closure check` 由外部终验独立运行 | `drawings/DRW-0022.md` rev2 T06/C-19、X-06 与 `reviews/DRW-0022.rev2.review.json` |
