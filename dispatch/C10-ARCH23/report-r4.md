# C10-ARCH23 r4 验证回执

**实现、定向验证与独立复审均通过。** 新增或改变基线时校验一次 supervisor grant。已注册基线的重放和同 marker 复用在 grant 过期或撤销后继续通过。Astra r4 只读复审 P0/P1/P2 均为无，结论 `REVIEW: pass`，见 `codex-r4.md`；worker 内的两次启动失败记录保留在 `blocked.md`，外层会话已成功补跑。

## 改动统计

| 文件 | r4 增删 | 行数 |
|---|---:|---:|
| `src/codist/arch_ratchet.py` | +8 / −53 | 354 → 309 |
| `tests/test_arch_ratchet_anchor.py` | +74 / −49 | 527 → 552 |
| `dispatch/C10-ARCH23/ARCH-0001.rev23.draft.md` | +7 / −6 | 2659 → 2660 |

`arch_register.py` 保持 476 行，文件哈希与 r4 开工前一致。草稿只更新 §2.1 与 §9 的散文说明。

## 判定点

- 移除 `_approval_refs`、`_check_approval_grants`、逐条 ref 与 grant seq 的绑定，以及同额度变更字节的额外拒绝。`approval.capability_ref` 保留为结构化审批中的审计字段。
- 保留最新已注册 ARCH 取锚、散文区唯一 marker、ARCH 快照与固定基线的字节哈希、工作区字节校验、历史回滚目标确认和同 revision 幂等。
- 建锚、重钉、额度变更及切回历史基线都核验本次 grant 的 actor、对象、父注册后顺序、有效期、撤销及 canonical reason。reason 绑定路径、目标哈希、父哈希和额度差异。bootstrap 维持原 `changes=[]` 约定。同额度重钉仍需 grant。
- 保留 `codist/arch@4`、ledger schema 及两个事件的 payload。复用已注册 marker 无需重新验证历史 grant。

## 锚点测试逐项覆盖

- `test_bootstrap_preserves_the_four_legacy_warnings` 验证 rev23 无 grant 拒绝、获准建锚、保留历史四条告警及重建。
- `test_capability_ref_is_not_an_authorization` 验证伪造 ref 单独使用时拒绝，加入匹配 grant 后原候选可注册。
- `test_workspace_edits_cannot_raise_the_400_line_limit` 验证工作区 hash 不符、无 grant 抬高额度、固定基线删改及重建失败。
- `test_rebuild_reports_orphan_baseline_without_writing` 验证 dry-run 报告孤立基线且原文件和 registry 不变。
- `test_growth_grant_rejects_wrong_identity_hash_expiry_and_changes` 验证错误 revision、路径、目标及父哈希、过期、错误或重复差异、非 canonical reason 及撤销均被拒绝。
- `test_authorized_growth_stops_at_its_new_ceiling` 验证获准新增或上调额度、越过新上限拒绝、到达审批上限仍给告警。
- `test_changed_bytes_with_same_ceiling_require_a_grant_to_repin` 验证哈希变化但额度相同时，无 grant 拒绝，匹配 `changes=[]` 的 grant 放行。
- `test_marker_must_be_unique_in_prose_and_use_a_fixed_path` 验证缺失、重复、代码围栏内、大小写不符、越界及错位路径均被拒绝。
- `test_replay_is_byte_exact_and_does_not_reauthorize` 验证到期后同字节幂等，候选散文改写或已登记快照篡改均被拒绝。
- `test_snapshot_with_verified_hash_cannot_omit_the_marker_after_bootstrap_revision` 验证哈希匹配但缺 marker 的注册快照在检查和重建时仍被拒绝。
- `test_grant_for_previous_parent_is_stale_even_if_ceiling_is_unchanged` 验证父注册推进后，旧 seq 的 grant 失效，即使父基线哈希相同。
- `test_registered_baseline_survives_grant_expiry_and_revocation` 验证 expiry、`grant_id`、`capability_ref`、`cause_seq` 四种结束方式下，rev23/24 重放和 rev25 同 marker 注册均通过，且原告警一致。
- `test_registration_discards_warning_after_grant_revoked_between_checks` 验证新变更的 grant 在预检后被撤销时，锁内拒绝，回执告警为空，账本仅新增撤销事件且无 rev24 快照。
- `test_registration_discards_preflight_warning_when_new_grant_expires` 验证预检实际产生棘轮告警，锁内发现新 grant 到期后清除告警，账本及快照均无注册副作用。
- `test_rollback_requires_current_grant_and_preserves_historical_approval` 验证回滚 grant 的父、目标及差异必须正确，历史 operator/grant 两种 ref 都可留存，后续同 marker 告警一致。
- `test_workspace_approval_reference_edit_rejects_unchanged_ceiling` 验证直接修改工作区 ref 即使额度不变也会遭哈希校验拒绝。
- `test_registration_rereads_parent_after_successful_preflight` 验证预检后父事件变更时，锁内重读并拒绝已失效的 grant。
- `test_registered_rev22_reports_unmapped_module_and_import` 验证 rev22 的模块归属与导入诊断仍生效。
- `test_concurrent_candidates_cannot_publish_different_snapshots` 验证并发的不同 rev24 候选只发布一份快照，账本记录与快照哈希匹配。

## 验证命令

| 命令 | 退出码 | 结果 |
|---|---:|---|
| `{python} -m unittest tests.test_arch_ratchet_anchor tests.test_arch_review tests.test_arch_register tests.test_arch_snapshot tests.test_arch_v4_gates tests.test_arch_schema_versions tests.test_arch_progression -v` | 0 | 85 项通过，测试进程未发出 warning。见 `run/20-r4-targeted-tests.out`。 |
| `{python} -m codist.arch check dispatch/C10-ARCH23/ARCH-0001.rev23.draft.md` | 0 | findings 为 0。4 条 `W_ARCH_RATCHET_APPROVED`，1 条 `W_ARCH_BUDGET_UNCALIBRATED`。见 `run/21-r4-draft-check.out`。 |
| `git --no-optional-locks diff --check -- src/codist/arch_ratchet.py` | 0 | 文件范围、行数及保护对象哈希见 `run/22-r4-scope-and-diff.out`。 |

§4 的十个验收场景均有定向测试。全量与注册后门禁由督导验收。独立复审已由外层会话补跑，结论 pass（`codex-r4.md`）；worker 内两次启动失败证据见 `run/23-r4-review-attempt.out` 和 `run/24-r4-review-retry.out`。

未写 Git、未动真实 ARCH/ledger，未注册 rev23。
