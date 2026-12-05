STATUS: done

# DRW-0023 rev10 / T07 回执

**结论：** AC-186/c1–c3、AC-187/c1–c2 全部通过，R7 独立自评审 `pass`（P0/P1/P2 = 0/0/0）。提交督导验收；未写 Git 或正式账本。图纸 `drawing_hash=915156fa67da630ed987fa08a7ff5a63840214f4330f692fc1bfafd75396f6c2`；`next --json` 与预检的可执行目标均为 `DRW-0023/T07`，账本 L1 为 `T07/current`。

## 1. 变更文件

- `src/codist/worker.py`：标准 `run/status/watch`；最小依据、精确 L1/L2、禁止写集与终态交付。
- `src/codist/codes.py`：登记 `BLOCK_ROUTE_MISMATCH` 及 worker 上下文、禁止写集拒绝码；保留既有码。
- `src/codist/next.py`：投影已激活 revision 的当前任务，与最新已验证图纸的候选事实分开。
- `src/codist/next_model.py`：普通输出与预检共用三轴、执行目标和派工文案；未激活只建议候选。
- `src/codist/ledger_view.py`：仅让 `empty_skeleton` 判定的合法空骨架投影为零事件。
- `src/codist/channel_adapter.py`：已知未启动单独失败；DSH 可能已启动但终态不明返回 `terminal_state_unverifiable`，不改桥接。
- `tests/test_worker_entry.py`：从 CLI 入口驱动五种制品、align、L1/L2、禁止写集和终态回执。
- `tests/test_ledger_view.py`：合法空骨架与损坏账本区别回归。
- `tests/test_channel_adapter.py`：DSH 终态不可证与已知启动前失败的离线回归。

## 2. Case 与证据

下表命令前缀统一为 `py -m unittest tests.test_worker_entry.WorkerEntry.`；完整命令/输出见 `c01-red.out`、`r7-gates.out`（均在本目录）。

| Case | 命令末段 | 退出码与关键输出 |
|---|---|---|
| C-01 真红 | `test_routes_all_artifacts_and_align` | `1`：实现前 `ModuleNotFoundError: No module named 'tests.test_worker_entry'` |
| AC-186/c1 · C-02 | `test_routes_all_artifacts_and_align` | `0`：五种制品路由、align、`BLOCK_ROUTE_MISMATCH` |
| AC-186/c2 · C-03 | `test_code_context_excludes_unrelated_tasks` | `0`：L1 内联 **457 UTF-8 字节**，L2 缺席→活跃→缺席；无整图或无关任务正文 |
| AC-186/c3 · C-04 | `test_code_slice_includes_linked_requirements_and_module_constraints` | `0`：单任务关联 REQ/AC、ARCH 模块/组件/层约束 |
| AC-187/c1 · C-05 | `test_legitimate_workspace_edits_without_allowlist` | `0`：拆分代码、增加夹具、修改草稿/正文均不拦，无路径允许集 |
| AC-187/c2 · C-06 | `test_denylist_breach_is_detected_and_audited` | `0`：fake 轮终态 `failed`，三类路径留痕；W-08 非法 stage 为 `E_FIELD_OUT_OF_RANGE`，未写 `dispatch.started` |

- 三类路径证据：**新增** `ledger/added.txt`、`other/REGISTRY.json`；**删除** `nested/project/REGISTRY.json`；**修改** `ledger/replace-me.txt`、`drawings/DRW-0001.md` 确认块。`denylist.json` 逐项记录前后指纹，失败信封带 `BLOCK_WORKER_DENYLIST`。
- `py -m unittest tests.test_worker_entry.WorkerEntry` → `0`，25 项；相关套件 → `0`，97 项（独立发现计数与执行结果相同）。`py -m codist.worker run --help` → `0`。`py -m codist.arch check arch/ARCH-0001.md` → `0`；共 8 条 `W_ARCH_PLANNED_MATERIALIZED`，本任务新增 `worker.py` 这一条，无错误。
- 真实 DSH 入队探针（`r2-live-smoke.out`）：`deepseek-account / deepseek-flash / high`，bridge 退出 `0`、标准入口退出 `2`，实际内联 L1 **675 UTF-8 字节**，`channel_deferred / terminal_state_unverifiable` 已落 inbox。未做收尾禁止写集核查、未写成功 `dispatch.ended`；探针前后账本事件流一致。这不是任务通过证据。

## 3. R1 九条处置

下列 `test_*` 可用同一 `py -m unittest tests.test_worker_entry.WorkerEntry.` 前缀执行；每条退出 `0`，逐条输出在 `r4-gates.out`，最终版本在 `r7-gates.out` 全量回归复验。

1. **P1 #1**：`test_initialized_empty_ledger_dispatches_requirements` 真初始化空骨架并走 requirements 入 fake，L1 与独立投影一致；`py -m unittest tests.test_ledger_view.LedgerView.test_initialized_empty_ledger_projects_zero_events_but_corruption_is_rejected` → `0`，损坏仍拒绝。
2. **P1 #2**：`test_code_context_excludes_unrelated_tasks`；生产调用 `build_tier(root, 1, now=stamp)` 不传 `stage`，与独立无覆盖投影逐字节比对；L1 有自审上限/轮次，空 L2 完全省略。
3. **P1 #3**：`test_drawing_rejects_stale_plan_pins`、`test_drawing_rejects_plan_pin_hash_drift_for_same_revision`；图纸依据按确认计划的 PRD/ARCH pin 加载，同 ID 新注册或 hash 不符即拒。
4. **P1 #4**：`test_code_routes_to_second_ready_task_activated_by_supervisor`、`test_code_routes_to_active_drawing_not_later_validated_drawing`；用 revision-scoped `current_task`，候选无执行权，普通与预检的 `action/target` 一致。
5. **P1 #5**：`test_undecodable_registered_confirmation_is_audited`、`test_recursive_registered_confirmation_is_audited`；不可解码按实际路径落审计错误并交 `failed` 信封。
6. **P1 #6**：`test_protected_links_and_linked_ancestors_fail_before_dispatch`、`test_audited_internal_alias_does_not_block_dispatch_or_hide_registry_change`；已知受保护链接/祖先拒派；已审计根内的普通目录别名不能绕过真实注册表核查。
7. **P2 #7**：`test_confirmation_scope_ignores_unregistered_canonical_draft`；确认绑定 `artifact id + rev`，较新 canonical 草稿可改，已注册历史确认不可改。
8. **P2 #8**：`test_code_module_scope_uses_retirement_path_and_explicit_authority`、`test_code_module_scope_does_not_guess_by_basename`；按 `retires/authority_of` 和完整路径归属，不猜 basename。
9. **P2 #9**：`test_channel_project_elsewhere_is_explicitly_rejected`；配置指向别的执行根显式报 `BLOCK_WORKER_CONTEXT`，不静默当作通道不可用。

## 4. 独立自评审

- `review-r1.json`：`fail`，6 P1 / 3 P2；以上逐条处置。`review-r2.json`：`fail`，4 P1 / 1 P2；另补独占审计收据（`test_audit_destination_collision_preserves_protected_file`）、激活图纸、DSH 返回超时、递归解码和 canonical 计划审计（`test_plan_audit_compares_canonical_content_not_formatting`）。
- `review-r3.json`：`fail`，1 P1 / 1 P2；补桥接后清理失败（`test_dsh_bridge_prompt_cleanup_failure_defers_without_audit`）、`action/target` 相符。`review-r4.json`：`fail`，1 P1 / 1 P2；补 raised timeout 和启动前流打开失败（`test_dsh_bridge_raised_timeout_delivers_deferred_envelope`、`test_dsh_bridge_local_stream_failure_does_not_start_process`）。
- `review-r5.json`：`fail`，1 P1 / 1 P2；补异常链重试超时、Linux pipe/status 与 Windows job 启动前失败（`test_dsh_bridge_linux_pipe_and_status_setup_fail_before_spawn`、`test_dsh_bridge_windows_job_setup_fails_before_spawn`；`r6-gates.out`）。`review-r6.json`：`fail`，1 P1；仅在 `Popen` 之前归类未启动（`test_dsh_os_error_at_spawn_boundary_defers_without_audit`；`r7-gates.out`）。这些新增回归退出均为 `0`。
- **`review-r7.json`：`pass`，findings=[]。** 按 `scripts/review.py`、`gpt-6.2-astra`、`high` 自评审，判定落盘后写本回执。

## 5. 已知风险与边界

- **FALSE_CONSUMER**：`worker.main → agents_config.resolve / config.main(read) / channel_adapter.execute / WorkerRunStatus → write_status / worker_notifier.deliver / ledger_view.build_tier → deferred_resume.resume_hints → resume_hint`。`test_deferred_projection_and_status_cli_use_real_consumers` 验证实际 deferred 夹具与 `status/watch` 路径，不靠声明充数。
- **DENYLIST_DIFF**：新增/删除/修改分别有断言和路径证据；错误也落单独审计项。确认审计按已注册 ID/rev；只拒禁止写集，普通工作区编辑不受声明路径白名单控制。按裁定三，DSH 无可证终态时严格延期；收尾检查由可确定终态的 fake 验收。
- `tests.test_next_stage.StageBoundaryTest.test_real_root_enters_m8_drawing_after_m7b_closed` 固定假设真实仓还未有 M8 图纸。在当前账本上，用 HEAD 的 `next.py` 亦读出 DRW-0023 rev10（预期旧状态不成立）；其余 12 项 stage 夹具通过。未改该用例或账本。
