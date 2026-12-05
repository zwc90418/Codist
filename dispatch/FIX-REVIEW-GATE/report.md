# FIX-REVIEW-GATE 回执

## 结论

`prd register` 现在认 `codist/review@2` 报告：命中 exact schema 时交给 `review_checks.gates` 判，`pass` / `pass-with-notes` 放行，其余原样返回 gate 的 findings；legacy 评审记录与 `.placeholder.json` 仍走 `review_placeholder.require_record`，没有分叉出第二套 P0–P3 或 stale 规则。

验收结果分开写：

- **硬判据（本任务直接相关）**：新增 t1–t7 全绿（7 tests / OK / exit 0）；定向 5 个模块 **102 tests / OK / exit 0**；`codist.doctor --skills` **exit 0**。
- **全量套件**：`Ran 2895 tests`、**exit 1、21 failures**。逐条归因见下：**19 条为 PRD rev32 未注册/未重生成派生文件的中间态，2 条为既存漂移，归因于本次改动的 0 条**。没有为绿放宽或删除任何既有断言。
- **真实仓库只读探针**：对 `prd/PRD-0001.md`（rev32）调用 `prd._review_gate(root, block, prd_hash(block), path)` → `[]`，不再出现 legacy 的 `E_REVIEW_RECORD_INCOMPLETE /artifact` / `缺 scope`。按派工要求**没有跑**真实 `prd register`。

自评审最终 `P0=0 P1=0 P2=0 P3=0`（三轮；前两轮各 1 条 P2，均已修复并加回归测试）。

## 改了哪几行

本任务只改 `src/codist/prd.py` 与新增测试；`prd.py` 里另有本任务开始前工作区就存在的未提交 `_verdict` 重构，不是本任务改的，也未触碰其语义。

| 位置 | 改动 |
|---|---|
| `src/codist/prd.py:35` | 新增 `import hashlib`（快照/字节的 sha256） |
| `src/codist/prd.py:419-461` | `_review_gate(root, block, digest, path=None, snapshot=None)`：读 `reviews/<id>.rev<rev>.review.json`，`schema == codist/review@2` 时转 `_review_checks_gate`；否则原样走 `require_record`。`path`/`snapshot` 是可选项，既有三参调用面不变 |
| `src/codist/prd.py:464-516` | `_review_artifact(...)`：用本次注册对象的独立绑定造 artifact（`kind/id/rev/label/path/sha256/bytes_len/scope{anchors:[],req_refs,ac_refs,tasks}`）。`snapshot` 给出时用它算字节哈希（不再二次读盘）；拿不到仓库相对路径或读不到字节时返回 block finding（fail-closed） |
| `src/codist/prd.py:519-546` | `_review_checks_gate(...)`：调用 `review_checks.gates(root, report=..., artifact=..., now=confirmation.at)`，只取 `registration`；`verdict in review_schema.PASSING_CONCLUSIONS` 放行，否则 `[dict(item) for item in verdict["findings"]]` 原样返回 |
| `src/codist/prd.py:606-614` | `register_file` 的调用点传 `path` 与锁内首次读入的 `text.encode("utf-8")` 快照 |
| `tests/test_prd_register_review_gate.py`（新增，330 行） | t1–t5（任务要求）+ t6/t7（自评审两条 P2 的回归锁）；全部临时根、假账本，不碰真实 `ledger/`、`prd/REGISTRY.json`、`reviews/` |

为什么不再分叉：

- legacy 记录/占位走原路径，历史注册不因 `@2` 支持而判红；
- `@2` 的判定只有 `review_checks#gates` 一处：`prd.py` 只提供独立 artifact 事实，不写 P0–P3 表、不写第二种 stale；
- `snapshot` 让“评审门核的字节”与“实际提交的机器块”是同一份，避免两次读盘之间的替换窗口；
- 根外路径不再回退 basename，避免门去核仓库里的同名文件。

## t1–t7 结果

命令：`py -m unittest tests.test_prd_register_review_gate` → `Ran 7 tests` / `OK` / `exit 0`（原始输出见 `gates.log`）。

| t | 场景 | 实际结果 |
|---|---|---|
| t1 | `@2` `conclusion=pass` | 注册成功；账本恰好多一条 `prd.registered`；REGISTRY 恰好多一条 |
| t2 | `@2` 带未闭环 P1 | 拒绝，码 `E_MILESTONE_NOT_READY`（来自 `gates`），无 `E_REVIEW_RECORD_INCOMPLETE`，无事件/REGISTRY |
| t3 | `@2` 的 `input.artifact.sha256` 与文件字节不符 | 拒绝，码 `E_REVIEW_RECORD_STALE`，无事件/REGISTRY |
| t4 | 只有 `.placeholder.json` | 放行；并用 mock 证明 **没有**走 `gates`（仍走 `require_record`） |
| t5 | legacy `codist/prd-review@1` 记录 | 与 t4 一致：放行；并证明没有走 `gates` |
| t6 | 首次读入 A 后在门里换成 B，报告绑 B（自评审 P2） | 拒绝，码 `E_REVIEW_RECORD_STALE`，无事件/REGISTRY |
| t7 | 目标在 root 外、root 内有同名同字节文件（自评审 P2） | 拒绝，码 `E_FIELD_MISSING /artifact/path`，无事件/REGISTRY |

t6/t7 的反向验证（只读探针，不改仓库）：把 `_review_artifact` 临时改回“忽略快照”/“回退 basename”，两个测试都会以 `ok=True` 失败；说明它们锁的是真实缺陷，不是提前拒绝造成的假绿。

legacy 回归：`py -m unittest tests.test_artifact_review.ReviewGateWiringTest tests.test_review_placeholder tests.test_prd_review_waiver tests.test_review_record` → **41 tests / OK / exit 0**，四个注册门仍都调 `require_record`，既有 legacy 兼容不变。

## 验收命令

环境：`{py}=py`（Python 3.12.9）、`$env:PYTHONPATH='F:\codist\src'`、`$env:PYTHONIOENCODING='utf-8'`。完整输出见 `dispatch/FIX-REVIEW-GATE/gates.log`。

| # | 命令 | 退出码 | 结果 |
|---|---|---|---|
| 1 | `py -m unittest tests.test_prd_register_review_gate` | **0** | `Ran 7 tests` / `OK` |
| 2 | `py -m unittest tests.test_prd_register tests.test_prd_register_baseline tests.test_prd_registration tests.test_review_gate tests.test_m6_review` | **0** | `Ran 102 tests` / `OK`。注：仓库里不存在 `tests.test_review_gate`，实际跑的是 `tests.test_review_gate_roots`（同属评审门接线/根夹具） |
| 3 | `py -m codist.doctor --skills` | **0** | 五片 skill + 路由齐全；32 条 `{python} -m codist.*` 引用全部被支持 |
| 4 | `py -m unittest discover -s tests -t .`（额外） | **1** | `Ran 2895 tests` / `FAILED (failures=21)`；逐条归因见下，完整日志 `dispatch/FIX-REVIEW-GATE/full-suite.log` |

## 全量套件 21 条失败：逐条归因

现场前提（不是本任务改出来的）：`prd/PRD-0001.md` 与 `docs/prd-contract-baseline.json` 已是 rev32，但 `prd/REGISTRY.json` 与账本仍 rev31；`docs/PROGRESS.md`、`docs/MILESTONES.draft.md` 仍是 rev31/旧需求集的派生结果。

| # | 用例 | 失败证据 | 归因 |
|---|---|---|---|
| 1 | `test_artifact_review.PrdOperatorConfirmationTest.test_current_prd_block_is_operator_signed` | `confirmation.by` 实测 `agent`，断言 `operator` | **中间态**：rev32 正文按 `prd confirm --by agent` 签署（既有 rev29 特例之外的当版状态） |
| 2 | `test_check_registry.CheckRegistryTest.test_event_only_is_accepted` | `drawing.check_file` 返回 2 条 `E_PRD_HASH_MISMATCH`：REGISTRY 没有 rev32 | **中间态**：rev32 未注册 |
| 3 | `...test_first_registration_without_checkers_is_rejected_by_default` | 期望 `E_CHECK_MISSING`，实际只剩 `E_PRD_HASH_MISMATCH` | **中间态**：rev32 未注册抢先报错 |
| 4 | `...test_hash_conflict_is_a_registry_mismatch` | 期望 `E_REGISTRY_MISMATCH`，实际 `E_PRD_HASH_MISMATCH` | **中间态**：同上 |
| 5 | `...test_registry_only_is_rejected` | 期望 `E_REGISTRY_MISMATCH`，实际 `E_PRD_HASH_MISMATCH` | **中间态**：同上 |
| 6 | `...test_require_checks_rejects_one_missing_checker` | 输出只有 `E_PRD_HASH_MISMATCH`，无 `E_CHECK_MISSING` | **中间态**：同上 |
| 7 | `...test_single_drawing_check_does_not_shrink_global_owners` | `drawing.check_file` 返回 2 条 `E_PRD_HASH_MISMATCH` | **中间态**：同上 |
| 8 | `test_cli_exit.CliExitTest.test_clean_copy_commands_succeed`（`codist.milestones check`） | `E_MS_REQ_ORPHAN`：REQ-140/141/142… 没有归属里程碑 | **中间态**：rev32 需求增量未编排进 `docs/MILESTONES.draft.md` |
| 9 | `...test_clean_copy_commands_succeed`（`codist.plan --check`） | `E_PROGRESS_STALE` | **中间态**：`docs/PROGRESS.md` 未按 rev32 重生成 |
| 10 | `...test_half_ledger_commands_have_coded_refusal`（milestones） | 半账本拒绝前先输出 `E_MS_REQ_ORPHAN` | **中间态**：同 #8 |
| 11 | `...test_milestones_check_reads_the_registered_pin` | 同上，先输出 `E_MS_REQ_ORPHAN` | **中间态**：同 #8 |
| 12 | `test_contract_e2e.RealRepoE2ETest.test_plan_check_is_green` | `plan --check` exit 2：`E_PROGRESS_STALE` | **中间态**：同 #9 |
| 13 | `test_drawing_codes_have_fix.DrawingCodesHaveFixTest.test_document_is_a_projection_of_the_constants`（`E_DRY_RUN_OPEN`） | 文档里的 `fix` 与 `drawing_codes` 常量不一致 | **既存漂移**：非中间态、非本次改动（代码与文档的既有差异） |
| 14 | `test_install_clean_env.CleanEnvironmentInstallTest.test_editable_install_then_plan_write_and_check` | 生成 PROGRESS 152 REQ，仓库 PROGRESS 139 REQ | **中间态**：rev32 增量未重生成 PROGRESS |
| 15 | `test_install_clean_env.RealRepoPlanCheckTest.test_plan_check_is_green` | `E_PROGRESS_STALE` | **中间态**：同 #9 |
| 16 | `test_m5_gates.GatesTest.test_milestones_check` | `E_MS_REQ_ORPHAN`：REQ-140… | **中间态**：同 #8 |
| 17 | `test_m5_gates.GatesTest.test_plan_check` | `E_PROGRESS_STALE` | **中间态**：同 #9 |
| 18 | `test_m5_progress.ProgressRegenerationTest.test_write_then_check_matches_real_progress` | 生成 152 REQ vs 仓库 139 REQ | **中间态**：同 #14 |
| 19 | `test_next_stage.StageBoundaryTest.test_real_root_starts_the_m6_drawing_after_m5c_closed` | 实测 `M7`，断言 `M6` | **中间态**：M7 已在同一工作区推进 |
| 20 | `test_registration_idempotent.RegistrationIdempotentTest.test_first_registration_adds_one_then_repeat_adds_zero` | `drawing.check_file` 返回 `E_PRD_HASH_MISMATCH` rev32 | **中间态**：rev32 未注册 |
| 21 | `test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger` | M6 gaps：AC-152 目标 `tests.test_worker_contract` 不存在；AC-42、DRW-0016/T05/C-03、DRW-0019/T03/C-07 exit 2 | **既存漂移**：M6 AC 目标缺失，非本次改动 |

统计：**19 条中间态 + 2 条既存漂移 + 0 条本次改动**。

补充证明：

- 上一轮 `dispatch/FIX-PRD-REGISTER/report.md` 记录的全量失败是 25 条；本轮 21 条是它的**严格子集**（少了 `test_claims_backfill`、`test_contract_e2e` 的 EP-05 两条、`test_sources_check_is_green` 共 4 条）。这 4 条本轮单独复跑 **4 tests / OK / exit 0**，与 rev32 评审报告/覆盖账本后来更新一致；本轮失败集合没有出现任何新用例。
- 21 条失败的用例方法没有一条进入 `prd.register_file` 的 `@2` 分支；`test_artifact_review` 模块里真正调用 `prd._review_gate` 的 `ReviewGateWiringTest` 本轮通过，失败的是同模块的 `PrdOperatorConfirmationTest`（`confirmation.by` 的中间态断言）。新代码路径由 t1–t7 覆盖，全部通过。

## 自评审

命令（仓库根，只读）：

```
codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/FIX-REVIEW-GATE/self-review.md -
```

| 轮次 | 结论 | 处理 |
|---|---|---|
| r1（`self-review-r1.md`） | `P0=0 P1=0 P2=1 P3=0`：评审门二次读盘，可能“评 B 却注册 A” | 加 `snapshot`：用锁内首次读入的字节造 artifact；加 t6 锁定。验证忽略快照时 t6 会失败 |
| r2（`self-review-r2.md`） | `P0=0 P1=0 P2=1 P3=0`：根外路径回退 basename，可能核到仓库内同名文件 | 根外/解析失败直接返回 `E_FIELD_MISSING /artifact/path`；加 t7 锁定。验证回退 basename 时 t7 会失败 |
| r3（`self-review.md`，最终） | **`P0=0 P1=0 P2=0 P3=0`** | 两条 P2 均确认消除；未发现新 P0/P1/P2/P3 |

## git diff（本任务相关）

`src/codist/prd.py` 的 `git diff --stat` 为 `207 +/-`（179 insertions / 28 deletions），其中包含本任务开始前就存在的 `_verdict` 重构（约 66 insertions / 25 deletions）。本任务实际改动是上表列出的 4 个区块 + `import hashlib`；新增 `tests/test_prd_register_review_gate.py`（330 行，未跟踪）。任务目录下的 `report.md`、`gates.log`、`full-suite.log`、`self-review*.md` 是回执与证据，不是产品代码。
