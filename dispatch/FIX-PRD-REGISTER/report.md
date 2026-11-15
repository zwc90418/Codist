# FIX-PRD-REGISTER 回执

## 结论

`prd register` 现在与 `prd check` 共用同一个判定面 `_verdict`：契约债基线命中的存量债降级为 warn、不阻断注册；基线外的新债、旧 pin、stale 条目、过期条目仍然阻止注册。`check` 的判定顺序与退出码未变。

两类验收结果分开写：

- **硬判据（本次改动直接相关）**：新增 t1–t4 与 8 个直接相关模块/用例，共 **191 tests，exit 0，OK**。
- **全量套件**：`Ran 2888 tests`，**exit 1，25 failures**。逐条归因见下表：**23 条为 rev32 未注册 / M7 需求增量的中间态影响，2 条为既存漂移；归因于本次改动的为 0 条**。没有为绿放宽或删除任何既有断言。

自评审 P0/P1/P2 = 0。

## 改了什么

只改了两处（其余工作区改动是本任务开始前就存在的，未触碰）：

1. `src/codist/prd.py`
   - 新增 `_verdict(path, root, *, stage, include_warnings, today, registry_entries=None, source=None)`（`src/codist/prd.py:139`）：把 `validate_machine`、签名身份、术语表、需求引用、契约债基线降级、warning 过滤收成唯一判定面。
   - `check_file` 改为直接委托 `_verdict`（`src/codist/prd.py:117`），校验顺序、基线段、warning 过滤与 CLI 输出/退出码保持原样。
   - `register_file` 改为调用 `_verdict`（`src/codist/prd.py:444`、`:465`），失败判据是过滤后的 block findings 非空（`:474`）；成功时把 warn 原样放进 `warnings`。删除了 register 自己重复的 glossary / 需求引用 / identity 分支：前两者本来就在 `_verdict` 里，identity 与 `check_signature_identity` 是同一个判定。
   - 保留 register 原有的 registry-only 版本判定（`registry_entries` 参数），不把 `check` 的 `_full`（额外读账本与产物目录）硬塞给注册，避免破坏 registry/ledger 丢失后的修复路径。
   - `register_file` 新增可选 `today` 注入，供基线到期判定测试；CLI 不传，取系统日期。
2. 新增 `tests/test_prd_register_baseline.py`（151 行）
   - t1：基线命中 1 条 manual-debt → `register` 成功，账本恰好多一条 `prd.registered`。
   - t2：再加一条基线外的 readonly-command 债 → `register` 拒绝，码 `E_AC_UNVERIFIABLE`，账本无新事件。
   - t3：基线 pin 指 rev N-1 → `register` 拒绝，码 `E_PRD_BASELINE_PIN`。
   - t4：同一份 PRD 上 `check_file(include_warnings=False)` 的 findings 与注册拒绝时的 findings 完全相等。
   - 全部使用临时根与假账本；不写真实仓库的 `ledger/`、`prd/REGISTRY.json`、`docs/prd-contract-baseline.json`。

## 为什么

基线原来只在 `check_file` 里生效，`register_file` 直接调 `validate_machine`，所以「允许带着已冻结存量债升版」在注册这一步失效。现在两处都走 `_verdict`，基线语义只保留一份：

- 命中 items → warn `E_PRD_CONTRACT_DEBT`，不阻塞；
- 基线外新债 → 仍是 block；
- pin 与文件 revision/hash 不一致 → `E_PRD_BASELINE_PIN`；
- 基线条目没有对应 finding → `E_PRD_BASELINE_STALE`；
- `due` 早于注入的今天 → `E_PRD_BASELINE_OVERDUE`。

## 硬判据（本次改动直接相关）

命令：

```
py -m unittest tests.test_prd_register_baseline \
  tests.test_prd_register tests.test_prd_contract_baseline tests.test_prd_checks \
  tests.test_prd_registration tests.test_prd_fail_on \
  tests.test_audit_fixes.SignIdentity tests.test_ledger_read \
  tests.test_artifact_closure \
  tests.test_contract_e2e.RealRepoE2ETest.test_prd_check_warns_contract_debt_without_block
```

结果：**exit 0，`Ran 191 tests` / `OK`**。其中：

- `tests.test_prd_register_baseline`：4 tests / OK；t1–t4 覆盖基线命中、基线外新债、旧 pin、check/register 同源。
- 5 个 PRD 模块（register / contract_baseline / checks / registration / fail_on）：134 tests / OK。
- `tests.test_audit_fixes.SignIdentity`：register 删除重复 identity 分支后，签名身份用例仍全绿。
- `tests.test_ledger_read`、`tests.test_artifact_closure`：注册事件/产物/幂等路径全绿。
- 真实仓库 `test_prd_check_warns_contract_debt_without_block`：`prd check` exit 0、0 block、含 `E_PRD_CONTRACT_DEBT` 与 `E_AC_UNREACHABLE` warn。

真实仓库 `py -m codist.prd check prd/PRD-0001.md` 单独跑：exit 0，195 条 findings（117 条 `E_PRD_CONTRACT_DEBT`，其余为 `E_AC_UNREACHABLE` 等 warn），0 条 block。

## 验收命令

环境：`PYTHONPATH=src`、`PYTHONIOENCODING=utf-8`、`{py}=py`。完整输出见 `dispatch/FIX-PRD-REGISTER/gates.log`。

| # | 命令 | 退出码 | 结果 |
|---|---|---|---|
| 1 | `py -m unittest tests.test_prd_register_baseline` | **0** | `Ran 4 tests` / `OK` |
| 2 | `py -m unittest discover -s tests -t .` | **1** | `Ran 2888 tests` / `FAILED (failures=25)`；归因见下节 |
| 3 | `py -m codist.doctor --skills` | **0** | 五片 skill + 路由清单；32 条 `{python} -m codist.*` 引用全部被支持 |
| 4 | `py -m codist.ledger verify --full` | **0** | 无输出（通过） |

没有跑真仓库的 `prd register`（按派工要求留给督导验收后执行）；也没有试图修中间态。

## 全量套件 25 条失败：逐条归因

现场前提：`prd/PRD-0001.md` 已是 rev32（152 REQ / 178 AC）、`docs/prd-contract-baseline.json` 已重钉 rev32，但 `prd/REGISTRY.json` 与账本仍是 rev31。以下「中间态」均指这一现场，不是本次改动。

| # | 用例 | 失败证据 | 归因 |
|---|---|---|---|
| 1 | `test_artifact_review.PrdOperatorConfirmationTest.test_current_prd_block_is_operator_signed` | `confirmation.by` 实测 `agent`，断言 `operator` | 中间态：rev32 正文按 `confirm --by agent` 签署 |
| 2 | `test_check_registry.CheckRegistryTest.test_event_only_is_accepted` | `E_PRD_HASH_MISMATCH`：REGISTRY 没有 rev32 | 中间态：rev32 未注册 |
| 3 | `...test_first_registration_without_checkers_is_rejected_by_default` | 期望 `E_CHECK_MISSING`，实际只剩 `E_PRD_HASH_MISMATCH` | 中间态：rev32 未注册抢先报错 |
| 4 | `...test_hash_conflict_is_a_registry_mismatch` | 期望 `E_REGISTRY_MISMATCH`，实际 `E_PRD_HASH_MISMATCH` | 中间态：rev32 未注册 |
| 5 | `...test_registry_only_is_rejected` | 期望 `E_REGISTRY_MISMATCH`，实际 `E_PRD_HASH_MISMATCH` | 中间态：rev32 未注册 |
| 6 | `...test_require_checks_rejects_one_missing_checker` | 输出只有 `E_PRD_HASH_MISMATCH`，无 `E_CHECK_MISSING` | 中间态：rev32 未注册 |
| 7 | `...test_single_drawing_check_does_not_shrink_global_owners` | `drawing.check_file` 返回 2 条 `E_PRD_HASH_MISMATCH` | 中间态：rev32 未注册 |
| 8 | `test_claims_backfill.RepositoryClaimsTest.test_gate_is_clean` | `E_REQ_NO_CLAIM`：REQ-150 未被条款认领 | 中间态：M7/rev32 需求增量未编排 |
| 9 | `test_cli_exit.CliExitTest.test_clean_copy_commands_succeed`（milestones） | `E_MS_REQ_ORPHAN`：REQ-140 没有归属里程碑 | 中间态：M7 需求未归属里程碑 |
| 10 | `test_cli_exit.CliExitTest.test_clean_copy_commands_succeed`（plan） | `E_PROGRESS_STALE` | 中间态：PROGRESS 未按 rev32 重生成 |
| 11 | `...test_half_ledger_commands_have_coded_refusal` | 半账本拒绝前先输出 `E_MS_REQ_ORPHAN` | 中间态：同 #9 |
| 12 | `...test_milestones_check_reads_the_registered_pin` | 同上，先输出 `E_MS_REQ_ORPHAN` | 中间态：同 #9 |
| 13 | `test_contract_e2e.EightEntrypointsE2ETest.test_each_entrypoint_exits_expected`（EP-05） | `sources check` exit 2：REQ-150/151 `E_SRC_REQ_UNMAPPED` | 中间态：M7 需求无锚点认领 |
| 14 | `...test_first_line_matches_entrypoint`（EP-05） | 首行 `codist：4 个问题`，期望全绿 | 中间态：同 #13 |
| 15 | `test_contract_e2e.RealRepoE2ETest.test_plan_check_is_green` | `E_PROGRESS_STALE` | 中间态：PROGRESS 未重生成 |
| 16 | `...test_sources_check_is_green` | `E_SRC_REQ_UNMAPPED`：REQ-150/151 | 中间态：同 #13 |
| 17 | `test_drawing_codes_have_fix.DrawingCodesHaveFixTest.test_document_is_a_projection_of_the_constants` | `E_DRY_RUN_OPEN` 的 fix 文档与常量不一致 | **既存漂移**：非中间态、非本次改动 |
| 18 | `test_install_clean_env.CleanEnvironmentInstallTest.test_editable_install_then_plan_write_and_check` | 生成 PROGRESS 152 REQ，仓库 PROGRESS 139 REQ | 中间态：rev32 增量未重生成 PROGRESS |
| 19 | `...RealRepoPlanCheckTest.test_plan_check_is_green` | `E_PROGRESS_STALE` | 中间态：PROGRESS 未重生成 |
| 20 | `test_m5_gates.GatesTest.test_milestones_check` | `E_MS_REQ_ORPHAN`：REQ-140… | 中间态：同 #9 |
| 21 | `test_m5_gates.GatesTest.test_plan_check` | `E_PROGRESS_STALE` | 中间态：PROGRESS 未重生成 |
| 22 | `test_m5_progress.ProgressRegenerationTest.test_write_then_check_matches_real_progress` | 生成 PROGRESS 152 REQ vs 仓库 139 REQ | 中间态：同 #18 |
| 23 | `test_next_stage.StageBoundaryTest.test_real_root_starts_the_m6_drawing_after_m5c_closed` | 实测 `M7`，断言 `M6` | 中间态：M7 已推进（同一工作区现场） |
| 24 | `test_registration_idempotent.RegistrationIdempotentTest.test_first_registration_adds_one_then_repeat_adds_zero` | `drawing.check_file` 返回 `E_PRD_HASH_MISMATCH` rev32 | 中间态：rev32 未注册 |
| 25 | `test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger` | M6 gaps：AC-152 目标 `tests.test_worker_contract` 不存在；AC-42、DRW-0016/T05/C-03、DRW-0019/T03/C-07 exit 2 | **既存漂移**：M6 AC 目标缺失，非本次改动 |

统计：**23 条中间态 + 2 条既存漂移 + 0 条本次改动**。

补充证明：

- 用 `git show HEAD:src/codist/prd.py` 临时还原旧 `prd.py`（跑完立即恢复）后重跑代表模块：
  ```
  py -m unittest tests.test_check_registry tests.test_registration_idempotent \
    tests.test_m5_gates.GatesTest.test_milestones_check tests.test_m5_gates.GatesTest.test_plan_check
  Ran 12 tests in 2.250s
  FAILED (failures=9)
  ```
  同一批 9 条在改动后同样失败，与 `_verdict` 重构无因果关系。
- 新增测试第一次全量跑时曾额外触发 1 条 `tests.test_plan_segments` 失败：该测试要求 `tests/` 里任何 `current.jsonl` 字面量都登记在 allowlist 中，而新测试里有一句 `(root / "ledger" / "current.jsonl").exists()`。已删掉该句（断言“无新事件”由 `_events(root) == []` 与“无 REGISTRY”覆盖）；这不是放宽既有断言，第二次全量跑恢复为 25 条既存失败，`test_plan_segments` 通过。

## 原始输出（节选，完整见 gates.log）

```
$ py -m unittest tests.test_prd_register_baseline
....
----------------------------------------------------------------------
Ran 4 tests in 0.143s

OK

$ py -m unittest discover -s tests -t .
...
Ran 2888 tests in 563.946s

FAILED (failures=25)

$ py -m codist.doctor --skills
skills 清单（五片 skill + 一片路由；每片 <=200 行，路由 <=50 行）：
  slice  codist-requirements    45 行（上限 200）  记需求
  slice  codist-prd             70 行（上限 200）  出 PRD
  slice  codist-drawing         98 行（上限 200）  出图
  slice  codist-review          71 行（上限 200）  评审
  slice  codist-supervisor      58 行（上限 200）  督导
  router codist-router          36 行（上限 50）  路由
一次只加载一片：加载两片以上视为阶段判断错误。
命令核对：32 条 {python} -m codist.* 引用全部被工具支持。

$ py -m codist.ledger verify --full
（无输出）
```

## git diff --stat

本任务实际改动：

```
$ git diff --stat -- src/codist/prd.py
 src/codist/prd.py | 91 ++++++++++++++++++++++++++++++++++++++++---------------
 1 file changed, 66 insertions(+), 25 deletions(-)
```

新增未跟踪文件：`tests/test_prd_register_baseline.py`（151 行）。

完整 `git diff --stat`（含本任务开始前就存在的 `docs/prd-contract-baseline.json`、`prd/PRD-0001.md`、`reqdiscuss/codist/*` 改动，本任务未触碰）：

```
 docs/prd-contract-baseline.json           |   8 +-
 prd/PRD-0001.md                           | 690 ++++++++++++++++++++++++++++--
 reqdiscuss/codist/2026-11-15-m7-worker.md |   8 +
 reqdiscuss/codist/claims.json             |   8 +-
 reqdiscuss/codist/coverage.json           |   7 +-
 src/codist/prd.py                         |  91 ++--
 6 files changed, 755 insertions(+), 57 deletions(-)
```

## 自评审

- 轮次：1 轮。
- 命令（在仓库根执行）：`codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C . -o dispatch/FIX-PRD-REGISTER/self-review.md -`。
- 结论：**P0 = 0，P1 = 0，P2 = 0，可交**。评审确认基线语义只有 `evaluate` 一份、register 确实走该路径、warning 只过滤 warn、identity 无漏判、check 顺序与退出码未变、t1–t4 覆盖要求且只写临时根。
- 评审记录：`dispatch/FIX-PRD-REGISTER/self-review.md`。
- 本轮未产生需要修复的 P0/P1/P2，因此没有第二轮。
