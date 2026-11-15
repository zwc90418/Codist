STATUS: done

# GREEN-SUITE 回执：按督导收口指令保留 2 条红，断言不改绿

## 结论（真实数字）

- 全量：`py -m unittest discover -s tests -t .` → **Ran 2941 tests，FAILED (failures=2)**（`run/01-full.out`，359.987s）。
- 两条红就是督导要求保留的产品/数据缺口：
  1. `tests.test_portability.PortabilityTest.test_all_is_clean_and_frozen_count_is_not_zero`
  2. `tests.test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger`
- 17 条基线里 **15 条已绿**；上述 2 条按「产品缺口，应另派」保留红。
- 没有 skip / expectedFailure / `assertTrue(True)`；没有把两条红的断言改绿。
- 未 Git 提交；未改 `ledger/`、`prd/`、`arch/`、`drawings/`、`reviews/`。

## 两条红：成因与建议

### R1 `test_all_is_clean_and_frozen_count_is_not_zero`（portability）

- 现状：`py -m codist.portability check --all` **exit 2**，命中 21 处，分布在 15 个已提交的 `reviews/*.review.json`：`@2` 记录的 `exits[].cmd` 逐字保存了 `-C F:\codist`。
- 为什么本轮不修：`reviews/` 不许改（评审原文是证据，改写会使报告哈希/历史失真）；本轮也不登记新豁免（督导明确「豁免登记不归本轮」）。上一版加的 15 条 `docs/PORTABILITY-EXEMPTIONS.json` 已**精确撤回**，该文件现在与 HEAD 无 diff。
- 应另派：由操作员/有权方按 R1 登记带 owner、due、证据引用的冻结；或改评审记录生成器，不再把 `-C <绝对根>` 写进 `exits[].cmd`。两者任一落地后，这条测试自然回绿。

### R2 `test_m6_check_adds_no_prd_resigned_to_copy_ledger`（M6 收口）

- 现状：恢复原断言后，副本里 `closure check --milestone M6` **exit 2**，`assertEqual(code, 0, ...)` 这条红。
- 第一层成因：M6 收口（seq241）之后，`reviews/P2-DEBT.json` 补登了 5 条仍 open 的全局 P2 债（`RUN9-P2-04/05/06/07`、`HIST-P2-01`）；`review_debt.closure_gate` 对任何里程碑都据此退 2。
- 第二层成因：即使清掉这 5 条，PRD rev33 的 AC-152/c5 要求「code 类型走同一 @2 契约」，但 `src/codist/review_schema.py` 的 `TYPES` 仍是四类（code 评审归 M9），`closure check` 仍会在 AC-152/c5 红。
- 为什么本轮不修：清债/豁免归 reviews（不许动）；code 类型 @2 是产品实现（归 M9），不是夹具/期望/投影能补的。
- 应另派：① 按 DEC-10/operator 授权清债或收口；② M9/产品线实现 `code` 类型与五类验收，或把 c5 从 M6 的 AC-152 移到 M9 的 AC。两件事落地前，这条测试保持红是诚实的。

## 按督导指令撤回 / 恢复 / 保留

**撤回 / 恢复**

- 恢复 `MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger` 的**原始完整收口断言**：`closure check` 的 `code == 0`、`gaps == []`、counts 30/35/71/35、C-04 隔离与 `prd.resigned` 不变；该用例保持红。
- 撤回上一版新增的 15 条 `docs/PORTABILITY-EXEMPTIONS.json`（含 owner/evidence），文件已恢复 HEAD 状态；`test_all_is_clean…` 保持红。
- 不重建 `tests/test_worker_contract.py`；AC-152/c2/c5 缺口只在回执登记。
- 不再增加评审轮次；r3 为最后一轮。

**保留（已接受项）**

- `tests.test_audit_fixes.ReviewRecord.test_c6_pass_with_notes_registrable` 的真 `@2` 夹具（盘上 sha256/bytes_len、pins/materials/rubric/coverage、P2 owner+due、真实注册门）。
- `tests.test_artifact_review.review_evidence()` 的 `@2` 优先 + legacy 兜底；rev32 显式历史豁免。
- `tests.test_next_stage` 的 M7/DRW-0021/T01 期望；`tests.test_owner_handover` 的 ledger_core → DRW-0021/T06。
- EP-02 / EP-04 的当前输出落盘（`dispatch/GREEN-SUITE/run/`）；EP-04 的 E2E 期望按当前真实退出码记为 2（这是入口期望随现场更新，不是放宽 `test_all_is_clean…` 这条仓库不变量）。
- `tests.test_contract_e2e.py` 的 `COPY_IGNORE` 排除 `run/`：验收日志不进 E2E 副本，否则日志里的临时绝对路径会被 portability 当源码命中。
- 新写隔离用例 `MilestoneEvidenceIsolationTest.test_m6_write_evidence_is_isolated_on_copy` 保留且绿（直接跑 C-04/C-07/C-08 三条真实写命令，断言隔离、退出码、副本账本与夹具不变）。

## 17 条逐条状态

| # | 测试 | 类 | 状态 | 改了什么 / 依据 |
|---|---|---|---|---|
| 1 | `test_m5_gates.GatesTest.test_plan_check` | A | 绿 | `codist.plan --write` 重生成 `docs/PROGRESS.md`；`--check` 一致 |
| 2 | `test_contract_e2e.RealRepoE2ETest.test_plan_check_is_green` | A | 绿 | 同上；`run/03-plan-check.out` exit 0 |
| 3 | `test_install_clean_env.RealRepoPlanCheckTest.test_plan_check_is_green` | A | 绿 | 同上 |
| 4 | `test_cli_exit.CliExitTest.test_clean_copy_commands_succeed(command=('codist.plan','--check'))` | A | 绿 | 干净副本用同一 `docs/PROGRESS.md` |
| 5 | `test_m5_progress.ProgressRegenerationTest.test_write_then_check_matches_real_progress` | A | 绿 | 重生成产物与真实文件字节一致 |
| 6 | `test_install_clean_env.CleanEnvironmentInstallTest.test_editable_install_then_plan_write_and_check` | A | 绿 | 干净副本内 `--write` 后 `--check` |
| 7 | `test_audit_fixes.ReviewRecord.test_c6_pass_with_notes_registrable` | B | 绿 | 真 `@2` 夹具；真实 `codist.arch register`；P2 带 owner+due |
| 8 | `test_next_stage…test_real_root_starts_the_m6_drawing_after_m5c_closed`（旧名）→ `…the_m7_worker_drawing_after_m6_closed` | C | 绿 | 当前真实 `M7 / DRW-0021 / T01` |
| 9 | `test_contract_e2e…test_each_entrypoint_exits_expected(EP-02)` | C | 绿 | 期望 exit 2；当前 `prd_revision scan` 逐图点名 stale 钉版 |
| 10 | `test_contract_e2e…test_each_entrypoint_exits_expected(EP-04)` | C | 绿 | 期望 exit 2（当前 `portability --all` 的真实业务拒绝码；仓库不变量由第 16 条单独锁） |
| 11 | `test_contract_e2e…test_first_line_matches_entrypoint` | C | 绿 | EP-02 首行按当前 `E_PRD_HASH_MISMATCH … rev17→rev33 … REQ-03` |
| 12 | `test_owner_handover…(module='ledger_core')` | C | 绿 | `HANDOVER` 改为 DRW-0021/T06（DRW-0021 rev1 handover） |
| 13 | `test_artifact_review…test_every_registered_artifact_has_review_evidence` | D | 绿 | `review_evidence()` 认 `@2` 的 `input.artifact`，legacy 兜底；placeholder/debt 保留 |
| 14 | `test_artifact_review…test_every_prd_revision_is_confirmed_by_the_operator` | D | 绿 | rev32 显式 agent 历史豁免；未放宽成 `!= ""` |
| 15 | `test_drawing_codes_have_fix…(code='E_DRY_RUN_OPEN')` | E | 绿 | 文档 fix 改成 `drawing_codes.py` 逐字文案 |
| 16 | `test_portability.PortabilityTest.test_all_is_clean_and_frozen_count_is_not_zero` | C/数据 | **红** | 15 个 review 记录的 `-C F:\codist`；本轮撤回豁免，登记「应另派」 |
| 17 | `test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger` | C/产品 | **红** | 原收口断言已恢复；全局 P2 债 + AC-152/c5（code @2 未实现）挡住 M6 收口；登记「应另派」 |

另：新写隔离用例 `MilestoneEvidenceIsolationTest.test_m6_write_evidence_is_isolated_on_copy` 是第 17 条之外的补充验证，绿；不替代第 17 条的红。

## 自评审计数

- `codex-r1.md`：P0=0；P1×2（t12fix2 放行 AC-152/c5、兼容入口四类型冒充五类型）；P2×2（portability 豁免越界/缺 owner、入口输出未落盘）。
- `codex-r2.md`：P1②、P2④ 接受；P1①、P2③ 保持。
- `codex-r3.md`：P1①、P2③ 均接受，未决 0；但督导收口指令把这两项改为「保持红、登记应另派」，本回执按督导执行，**不再加评审轮次**。
- 未再跑 r4。

## 门禁退出码

| 命令 | 退出码 |
|---|---|
| `codist.plan --write`（`run/02-plan-write.out`） | 0 |
| `codist.plan --check`（`run/03-plan-check.out`） | 0 |
| `codist.doctor --skills`（`run/04-doctor.out`） | 0 |
| `codist.arch check arch/ARCH-0001.md`（`run/05-arch.out`） | 0 |
| `codist.milestones check docs/MILESTONES.draft.md`（`run/06-ms.out`） | 0 |
| `codist.prd check prd/PRD-0001.md`（`run/07-prd.out`） | 0 |
| 全量套件（`run/01-full.out`） | **1（2 failures / 2941 tests）** |

## 文件与边界

- 改动：`tests/test_artifact_review.py`、`tests/test_audit_fixes.py`、`tests/test_contract_e2e.py`、`tests/test_next_stage.py`、`tests/test_owner_handover.py`、`tests/test_t12fix2_write_isolation.py`、`docs/PROGRESS.md`（工具生成）、`docs/DRAWING-CODES.md`（一行 fix）、`dispatch/GREEN-SUITE/**`。
- `docs/PORTABILITY-EXEMPTIONS.json` 已恢复 HEAD，无 diff。
- `tests/test_worker_contract.py` 不存在（未重建）。
- `src/codist/**` 未改。
- 没碰：`ledger/`、`prd/`、`arch/`、`drawings/`、`reviews/`。
- 没有 Git 提交/暂存；没有用 `ask_user_question`。
- 旧名 → 新名：`test_real_root_starts_the_m6_drawing_after_m5c_closed` → `test_real_root_starts_the_m7_worker_drawing_after_m6_closed`。
