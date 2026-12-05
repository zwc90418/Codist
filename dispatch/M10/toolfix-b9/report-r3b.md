STATUS: done

# toolfix-b9 r3b

82 个注册许可错误、3 个督导代签失败和 3 条新增 alignment 回归均已消除。C-1 的绝对零错误门槛仍未达到。原样 HEAD 和本轮交付都复现同样的 26 failures、2 errors，逐条对照见下。只改了测试夹具，断言和 `src/` 的本轮改动均为零。

## 逐处处置

下表行号取自派工书。

| 位置 | 处置 |
|---|---|
| `test_deferred_resume.py:50` | 初始 `drawing.validated` 改用 `fixture_append`，沿用 validator、对象、载荷和 `AT`。 |
| `test_ledger_codes.py:33` | 保留。此处故意用 worker 角色尝试注册，原断言覆盖 `CapabilityError` 的旧类型和码值。角色检查先于注册许可检查，C-4 修前已通过此例。 |
| `test_m10_runtime.py:322` | 关闭包用例的 `milestones.confirmed` 改用 `fixture_append`，沿用 `QueueFixture` 的 validator 和 `AT`。 |
| `test_registration_transaction.py:193` | 保留真实 `tx.append`。这是收据已验证、两次参数错配被拒之后的正例，随后还验证许可消费后再次追加被拒。 |
| `test_registration_transaction.py:221` | 保留真实 `tx.append`。这是链尾变化后故意触发 `E_HEAD_MISMATCH` 的反例。 |
| `test_supervisor_queue.py:79` | `seed_drawing` 的 `drawing.validated` 改用 `fixture_append`。 |
| `test_supervisor_queue.py:398` | 队列耗尽场景的 `milestones.confirmed` 改用 `fixture_append`。 |

`test_registration_transaction.py` 全文件零改动。真正裸 `Ledger.append` 的 E1 仍对四类注册事件分别验证拒绝，覆盖默认方式和显式持锁方式。未验收据、错配、重复使用、跨实例、锁失效和链尾变化的事务断言也全部通过。

补完 `QueueFixture` 后，wake/preview 又暴露了共享的 `test_worker_entry.py` `WorkerEntry.add`。这个测试 helper 的四类注册事件分支改用 `fixture_append`，其余事件沿用原 `Ledger.append`。督导的三个代签失败来自授权后的计划确认和图纸注册。仅在授权后的测试 tick 中使用 `legacy_registration_fixture` 衔接尚未迁移的最终追加步骤，缺授权的 tick 仍直接运行。ARCH 仍走真实事务，原有阶段推进、授权、归档与投影断言照常执行。

## Alignment 回归

| 用例 | r3 后的第一处中断 | 夹具修法及保留的覆盖 |
|---|---|---|
| `AlignmentFlow.test_c1` | 无签名候选还没到签名门，`amend_file` 就因锁内实际日期与 `today=FIXED_DAY` 冲突抛 `ValueError`。合法候选随后还会遇到最终追加许可。 | 将 amend 阶段的锁内时钟固定在 `FIXED_DAY` 的本地中午。仅给合法 align 改版的最终 `drawing.validated` 接夹具。缺签名、未知 ARCH、受理前冻结及受理后解除的断言原样执行。 |
| `AlignmentFlow.test_c2` | 合法新图通过前置校验，`check_file` 在 `_commit` 追加 `drawing.validated` 时被拒。后续两个 amend 也依赖固定判定日。 | 给新图注册和锥外正例改版的最终追加接夹具，并固定 amend 锁内时钟。跨图 `depends_on`/`ref`、普通改版命中锥内 REQ 的拒绝断言原样执行。 |
| `AlignmentRegressionR2Test.test_p2_2_existing_drawing_keeps_historical_claim_and_adds_outside_req` | 复跑记录为 ERROR，合法 scope amend 先被锁内日期一致性检查打断。通过日期检查后仍需衔接最终追加。派工书列为 FAIL，三个套件的合计与本机复跑一致。 | 固定锁内时钟并仅给正例最终追加接夹具。保留旧任务后新增锥外 REQ 必须放行、改写旧 REQ 任务必须拒绝的原断言。 |

`NOW` 的 `+08:00` 时刻在本机 `-05:00` 是前一晚 23:00，因此 amend 夹具单独使用 `FIXED_DAY` 的本地中午。影响锥、派工与历史查询沿用原 `NOW`。另给既有红项 `test_c4` 的 CLI 最终追加接夹具，使它继续走到 HEAD 同一条 `gaps_mid` 断言。收口结果仍多出 `E_ALIGNMENT_REQUIRED`。C-2 其余两条红也在 HEAD 同一处断言失败。

## 验收复跑

命令与退出码在 `run/toolfix-b9-r3b/`。运行器通过 `git archive HEAD` 解出独立副本，再对修前、修后分别覆盖工作树的 `src/` 和 `tests/` 变更。各次运行使用自己的临时测试根和账本。HEAD 对照为 `659ce5ee` 的完整归档。[运行器](../../../run/toolfix-b9-r3b/verify.py) · [逐条对照](../../../run/toolfix-b9-r3b/comparison.out) · [证据摘要](../../../run/toolfix-b9-r3b/sha256.txt)

| 门禁 | r3 修前复现 | r3b 修后 | 证据 |
|---|---|---|---|
| C-1 督导 8 套 | 131 例，3 failures + 82 errors | 131 例，26 failures + 2 errors，逐条等于 HEAD。原 82 个注册许可错误和 3 个代签失败均消失。零错误门槛未过。 | [修前](../../../run/toolfix-b9-r3b/before-c1.out) · [修后](../../../run/toolfix-b9-r3b/c1.out) · [HEAD](../../../run/toolfix-b9-r3b/head-c1.out) |
| C-2 alignment | 31 例，3 failures + 3 errors | 31 例，只有 HEAD 的 3 failures，0 errors | [修前](../../../run/toolfix-b9-r3b/before-c2.out) · [修后](../../../run/toolfix-b9-r3b/c2.out) · [HEAD](../../../run/toolfix-b9-r3b/head-c2.out) |
| C-3 ARCH 棘轮、waiver | 棘轮 19 OK，waiver 10 例中 1 failure。与 C-2 合计 4 failures + 3 errors | 棘轮 19 OK。waiver 仍是 B18 的 `test_waiver_bound_to_finding_hash`，预期的 `LedgerError` 未抛出 | [棘轮](../../../run/toolfix-b9-r3b/c3-ratchet.out) · [waiver](../../../run/toolfix-b9-r3b/c3-waiver.out) |
| C-4 deferred/ledger/runtime/transaction | 39 例，13 errors | 39 OK，含原许可反例 | [修前](../../../run/toolfix-b9-r3b/before-c4.out) · [修后](../../../run/toolfix-b9-r3b/c4.out) |
| C-5 文档注册和评审 | 65 OK / 206 OK | 65 OK / 206 OK | [注册](../../../run/toolfix-b9-r3b/c5-registration.out) · [评审](../../../run/toolfix-b9-r3b/c5-review.out) |
| C-6 `src/` | 17 个已跟踪文件有入场改动，另外有未跟踪的新事务模块 | 全部源码文件 SHA-256 与入场一致，已跟踪补丁逐字节一致 | [stat](../../../run/toolfix-b9-r3b/c6.out) · [修前哈希](../../../run/toolfix-b9-r3b/before-src.json) · [修后哈希](../../../run/toolfix-b9-r3b/after-src.json) |
| C-7 diff / 禁写集 | 禁写状态为空 | `git diff --check` 退出 0，三个已有测试文件有 Git 换行转换提示，禁写状态为空 | [diff](../../../run/toolfix-b9-r3b/c7-diff.out) · [状态](../../../run/toolfix-b9-r3b/c7-deny.out) |

按 B18 早期记录，r3 夹具迁移治好了 `test_arch_ratchet_anchor` 的旧红，r3b 保持 19/19。派工书给出的历史 HEAD 快照为 14 failures + 1 error。本次 `659ce5ee` 的棘轮套件在 HEAD 已经 19/19，整组三套实际 HEAD 基线为 alignment 3 failures、waiver 1 failure、0 errors，与 r3 报告的棘轮 HEAD 复跑一致。[本次棘轮 HEAD](../../../run/toolfix-b9-r3b/head-c3-ratchet.out) · [B18](../../../docs/TODO.md#L1177)

### C-1 剩余的 HEAD 红项

两个 ERROR 都在 `tests.test_supervisor_wake.DirectDispatch`。测试读取 `run/inbox/*.done.json` 时文件不存在。同组多个正例中，旧假 worker 直接写的 bundle 被 host admission 判为 `E_REVIEW_RECORD_STALE`（`existing bundle unaccounted for by host admission state`）。这两项在 HEAD 和修后均出现，另需处理 wake/host-review 测试协议。

- `test_cold_start_consumes_envelope_arriving_on_next_tick`
- `test_ready_to_accept_without_supervisor`

25 个 wake failures 都在同一个 `DirectDispatch` 类。带参数的条目列出每个失败子例。

- `test_failed_report_pauses_for_repair_with_task_and_reason`
- `test_gate_output_changed_fails_closed`
- `test_one_action_per_tick_reviewing_chain_zero_new_review_and_supervisor`
- `test_other_task_grant_issued_and_proposal_decided_during_validation_advance`
- `test_real_gate_failure_overrides_worker_exit_zero`
- `test_red_and_green_same_command_advances_with_historical_red_evidence`
- `test_red_evidence_same_path_other_command_rejected`
- `test_red_evidence_without_optional_annotations_still_advances` 的 `no_actual_exit`、`no_gates_log_line`
- `test_red_step_missing_or_invalid_evidence_wakes` 的 `missing`、`bad_hash`、`too_new`、`out_exit_zero`、`all_exit_zero`、`out_exit_mismatch`、`no_report_row`、`no_receipt_gate`、`dup_actual_exit_invalid`
- `test_report_changed_after_reviewing_fails_closed`
- `test_same_task_event_or_evidence_change_during_validation_pauses` 的 `task_event`、`receipt_changed`、`proposal_decided`、`grant_issued`
- `test_unrelated_note_between_snapshots_does_not_block_completion`
- `test_unrelated_note_during_validation_still_advances_to_accept`

第 26 个 failure 是 `tests.test_supervisor_preview.Preview.test_b07_local_task_lock_and_concurrent_first_attempt`，首次派工实际返回 `wake / E_SUPERVISOR_WAKE_INVALID`，预期是 `dispatch`。

### C-2 剩余的 HEAD 红项

- `AlignmentFlow.test_c4`
- `AlignmentRegressionR2Test.test_p1_7_and_p2_4_closure_nested_symbol_and_dangling_symlink`
- `AlignmentRegressionR2Test.test_r1_p1_6_p2_2_p2_3_p2_4_additive_malformed_nul_and_shared_baseline`

### C-6 入场即有的源码差异

- `arch.py` 更新 ARCH 注册 CLI 帮助，`arch_ratchet.py` 传递事务时点，`arch_register.py` 接入锁内注册事务，`prd.py` 接入 PRD 注册事务与回放。
- `codes.py` 登记 ARCH 收据和旧夹具相关码值，`doctor.py` 接入旧夹具参数预检，`review_inputs.py` 暴露文档生效判据，`review_record_gate.py` 提供收据门和命令扫描。
- `ledger_codes.py` 承接追加时间戳校验，`ledger_core.py` 定义注册事件与许可上下文，`ledger_store.py` 在追加时核验许可，未跟踪的 `registration_transaction.py` 实现验收据和绑定许可的服务。
- `drawing.py` 使用锁内判定时点，`drawing_arch_pin.py` 调整依赖和收据校验，`drawing_checks.py` 统一判定日，`drawing_rituals.py` 在 apply 中贯穿同一时点。
- `supervisor.py` 接入 ARCH 代签事务，`supervisor_queue.py` 保留图纸代签归档的原始字节并读取注册时点。

## 断言与边界

断言变更清单为空。五个本轮改动的测试文件均与 HEAD 的断言表达式逐一比对，`test_ledger_codes.py` 同样核对。保留的事务反例文件未编辑。`src/` 净增减 0。drawing/milestones 生产迁移仍归 r4。HEAD 已有的 wake 错误和其他基线红项留待其各自任务处理。本轮没有 commit、stash、checkout 或暂存操作。[断言核对](../../../run/toolfix-b9-r3b/assertions.out)
