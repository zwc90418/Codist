# 全量套件收绿：把 17 条失败按「事实变了 / 夹具是假的 / 投影没重生成」三类修好

你是本仓施工 worker。这一轮只做一件事：让 `py -m unittest discover -s tests -t .` 全绿。当前 **17 条失败**，我按成因分好类，**不许放宽断言、不许删测试、不许把 red 改 green**；每一类只允许按下面的口径修。

## 现场事实（2026-11-16 03:25）

- PRD-0001 **rev33**（`confirmation.by=operator` + `authorization`，内容与 rev32 逐字相同）、ARCH-0001 **rev19**（pin-only）、MILESTONES **rev23**（11 个里程碑，M7 worker / M8 督导 / M9 代码评审，seq248）、DRW-0020 / DRW-0021 rev1 已注册（seq246/247）。
- 账本 248 条；`arch/impacts/PRD-0001.rev33__ARCH-0001.rev19.json` = none。
- 注册门现在认 `codist/review@2`（`reviews/<id>.rev<n>.review.json`，形状见 `reviews/PRD-0001.rev33.review.json`）。

## 失败清单与处置口径

### A. 投影/派生文件过期（只许用工具重生成，不许手改）

| 测试 | 处置 |
|---|---|
| `tests.test_m5_gates.GatesTest.test_plan_check` | 跑 `py -m codist.plan --write` 重生成 `docs/PROGRESS.md`，再 `--check` 必须 0 |
| `tests.test_contract_e2e.RealRepoE2ETest.test_plan_check_is_green` | 同上 |
| `tests.test_install_clean_env.RealRepoPlanCheckTest.test_plan_check_is_green` | 同上 |
| `tests.test_cli_exit.CliExitTest.test_clean_copy_commands_succeed(command=('codist.plan','--check'))` | 同上 |
| `tests.test_m5_progress.ProgressRegenerationTest.test_write_then_check_matches_real_progress` | 同上 |
| `tests.test_install_clean_env.CleanEnvironmentInstallTest.test_editable_install_then_plan_write_and_check` | 同上（这条如果在干净副本里跑，确认重生成后副本一致） |

### B. 测试夹具是「假 @2 报告」（改夹具，不改判据）

- `tests.test_audit_fixes.ReviewRecord.test_c6_pass_with_notes_registrable`：夹具是手写的假 `@2` 报告，本轮被 `review_checks` 按合同拒绝（`exit=2`）。**把夹具改成真形状**：`input.artifact` 绑真实字节哈希/长度、`input.pins`/`materials`/`rubric`/`coverage` 齐全、`conclusion="pass-with-notes"` 且带一条有 owner+due 的 P2，让「pass-with-notes 可注册」这条断言真正成立。不许把它改成 `pass`，也不许删这条用例。

### C. 期望值随现场变化（改期望到当前事实，并写清依据）

- `tests.test_next_stage.StageBoundaryTest.test_real_root_starts_the_m6_drawing_after_m5c_closed`：现在 M6/M7 都已确认且 M7 两图已注册，`next` 的下一动作不再是「开 DRW-0016」。把断言改到**当前真实根状态**（先跑 `py -m codist.next --json` / `py -m codist.next` 看实际输出），并把用例名/注释里的「m6 drawing」口径一起改（改名会动测试 id，允许，但要在报告里点名旧名→新名）。
- `tests.test_contract_e2e.EightEntrypointsE2ETest.test_each_entrypoint_exits_expected(entrypoint='EP-02'|'EP-04')` 与 `test_first_line_matches_entrypoint`：同样是现场变化导致入口期望不符。按**当前真实输出**核对后修正期望；修之前先跑一遍对应入口命令把真实 stdout/exit 贴进报告。若发现是**入口本身错了**（不是期望过期），停下写 `blocked.md`，不要改入口语义。
- `tests.test_owner_handover.OwnerHandoverTest.test_six_shared_modules_follow_the_handover_chain(module='ledger_core')`：交接链期望里 `ledger_core` 的目标图/任务过期。按当前图纸（DRW-0020/0021 的 `handover` 段）与 `drawings/` 真实内容更新期望，别改成空断言。

### D. 评审证据读取只认 legacy 形状（改读取面，让它认 `@2`）

- `tests.test_artifact_review.ArtifactReviewCoverageTest.test_every_registered_artifact_has_review_evidence`：`review_evidence()` 只读顶层 `artifact`，`@2` 记录在 `input.artifact` → 改成两种形状都认（`@2` 优先），并保留 placeholder/debt 两条路径。
- `tests.test_artifact_review.PrdOperatorConfirmationTest.test_every_prd_revision_is_confirmed_by_the_operator`：历史上 **rev32** 登记的是 `by=agent`（无 `authorization`），rev33 已按 `by=operator` + `authorization` 重落。给 rev32 加一条**显式豁免**（像 rev29 那样，写清「rev32 是 agent 落的历史版本，已由 rev33 重落并记录授权；历史版本不可改」），不许把整个断言放宽成 `!= ""`。

### E. 码表文档缺 fix 文案

- `tests.test_drawing_codes_have_fix.DrawingCodesHaveFixTest.test_document_is_a_projection_of_the_constants(code='E_DRY_RUN_OPEN')`：`docs/DRAWING-CODES.md` 缺 `E_DRY_RUN_OPEN` 的可执行 fix 行。按 `src/codist/drawing_codes.py` 里的真实 fix 文案补一行（只补文档，不改码）。

## 硬规矩

1. 只改：`tests/**`、`docs/PROGRESS.md`（用工具生成）、`docs/DRAWING-CODES.md`（只补那一行）、`src/codist/**` **仅当** A 类重生成需要；`dispatch/GREEN-SUITE/**`。不 Git、不动 `ledger/`、`prd/`、`arch/`、`drawings/`、`reviews/`。
2. 17 条失败必须逐条给出「改前失败原因 → 改了什么 → 现在为什么对」，**不许**用 `skip`/`expectedFailure`/`assertTrue(True)` 之类消音。
3. 若某条经查是**产品缺陷**（不是期望/夹具/投影问题），不修产品，写进 `report.md` 的「应另派」一节并说明；它仍是红的话在报告里单独列出，别硬改绿。
4. `report.md` 只在自评审落盘后写（首行 `STATUS: done`）；否则只写 `blocked.md`。
5. **不许用 `ask_user_question`**：卡住写 `blocked.md` 然后停。

## 验收命令

```bat
set PYTHONPATH=src
py -m unittest discover -s tests -t .          > run/01-full.out 2>&1
py -m codist.plan --write                      > run/02-plan-write.out 2>&1
py -m codist.plan --check                      > run/03-plan-check.out 2>&1
py -m codist.doctor --skills                   > run/04-doctor.out 2>&1
py -m codist.arch check arch/ARCH-0001.md      > run/05-arch.out 2>&1
py -m codist.milestones check docs/MILESTONES.draft.md > run/06-ms.out 2>&1
py -m codist.prd check prd/PRD-0001.md         > run/07-prd.out 2>&1
```

`01` 必须 `OK`；`03`–`07` 必须 exit 0。

## 自评审

题目 `dispatch/GREEN-SUITE/review-task-r1.md`（点名：有没有放宽断言、夹具是否真形状、期望值是否有当前输出为据、`@2` 读取面是否兼容 legacy）。然后：

```bat
Get-Content dispatch/GREEN-SUITE/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/GREEN-SUITE/codex-r1.md -
```

P0/P1/P2 修完复审到归零。

## 回执

`report.md` 写：17 条的逐条处置表（测试 → 分类 A/B/C/D/E → 改了什么 → 依据）、全量 tests 数与结果、`plan --check` 等五条门禁退出码、评审计数、明确没碰的目录与「没 Git」。
