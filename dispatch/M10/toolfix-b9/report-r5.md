# b9-r5 · 注册许可与候选绑定

## 七项修复与变异证据

下列命令均在对应守卫临时变异后运行，退出码均为 1。各次变异均恢复原字节，复验转绿。

### P0-1 · 许可由事务签发

移除模块级签发口。`_Transaction._commit` 仅在事务活动、收据核验已批准且事件属于注册事件时设置一次性许可。测试扫描整个 `src/`，确认 `_registration_permit.set(` 只出现于事务模块，并调用无收据事务验证拒写。历史夹具自行构造 canonical JSONL 和 HEAD，保留测试根保护和 actor 标记。临时账本追加夹具事件，再真实追加一条事件后，`codist.ledger verify --full` 退出 0。实现见 [事务签发](../../../src/codist/registration_transaction.py#L178) 和 [历史夹具](../../../tests/registration_support.py#L11)。

```powershell
python -X utf8 -B -m unittest tests.test_registration_transaction.RegistrationTransactionTest.test_only_receipt_approved_transaction_can_issue_permit tests.test_registration_transaction.RegistrationTransactionTest.test_transaction_refuses_append_before_receipt
```

临时删除 `_commit` 的 `or self._approved is None` 后，两例均报 `CapabilityError not raised`。红名为 `test_only_receipt_approved_transaction_can_issue_permit`、`test_transaction_refuses_append_before_receipt`。已恢复批准守卫。

### P0-2 · payload 与已核候选一致

四类事件共用账本校验器的身份和摘要字段定义。图纸在尝试签发前核对 ID、版本、主摘要、产物字节哈希和任务子集，使用已解析的候选块。计划事件对象核对 `PLAN` 和本次计划版本，payload 的 PRD ID 和版本核对候选的 PRD pin。任一绑定不符以 `E_CAPABILITY /registration` 拒绝。实现见 [候选绑定](../../../src/codist/registration_transaction.py#L153)。

```powershell
python -X utf8 -B -m unittest tests.test_registration_transaction.RegistrationTransactionTest.test_drawing_payload_is_bound_to_reviewed_candidate
```

把任务子集拒绝分支换成 `or False` 后，外来 `T9999` 被放行，`test_drawing_payload_is_bound_to_reviewed_candidate` 报 `CapabilityError not raised`。已恢复子集检查。

### P1-1 · 事务计算图纸旧收据门

事务使用已解析候选的 schema、ARCH pin 和锁内采用事件计算旧收据门，调用方传入的要求与计算值取 OR。实现见 [收据核验](../../../src/codist/registration_transaction.py#L84)。

```powershell
python -X utf8 -B -m unittest tests.test_registration_transaction.RegistrationTransactionTest.test_adopted_drawing_requires_legacy_gate_even_if_caller_opts_out
```

把计算分支变成恒假、保留调用方参数后，`test_adopted_drawing_requires_legacy_gate_even_if_caller_opts_out` 得到空 findings，期望为 `E_PLACEHOLDER_MISSING /`。已恢复计算分支。

### P1-2 · 代签识别历史精确撤销

授权投影和代签共用 `revocation_refs`。精确序号优先于 `cause_seq` 和授权引用。解析函数定义放在账本域层，`grant.py` 与 `supervisor_queue.py` 均导入该函数，以满足 ARCH 对域层到服务层导入的限制。实现见 [撤销解析](../../../src/codist/ledger_core.py#L43) 和 [代签匹配](../../../src/codist/supervisor_queue.py#L227)。

```powershell
python -X utf8 -B -m unittest tests.test_m10_grant.Grant.test_legacy_exact_revocation_blocks_stage_grant
```

禁用 `_OLD_SEQ` 匹配后，只有 `grant.recorded#N` 的撤销失效，`test_legacy_exact_revocation_blocks_stage_grant` 仍选中原 grant。已恢复旧格式匹配。

### P1-3 · 授权过期后精确重放

在核对注册事实、产物、归档、REGISTRY、正本字节和两条激活事件后，完整重放在锁内直接返回。需要落地的操作继续核对当前 repair grant。实现见 [重放判定](../../../src/codist/drawing_rituals.py#L224)。

```powershell
python -X utf8 -B -m unittest tests.test_registration_r4.RegistrationR4.test_g5_complete_apply_replays_after_grant_expiry
```

移除 grant 检查前的 `not replay` 条件后，`test_g5_complete_apply_replays_after_grant_expiry` 在到期时拿到 `E_CAPABILITY /apply`，期望成功且 seq 不变。已恢复重放短路。

### P1-4 · 签后归档可从受评原文核验

锁内核对围栏外字节、去掉 `confirmation` 的机器块、签名摘要，以及 grant 的序号和引用。归档采用通过派生校验的字节，内置签署与派生校验共用同一围栏边界。实现见 [派生校验](../../../src/codist/drawing_rituals.py#L99)。

```powershell
python -X utf8 -B -m unittest tests.test_registration_transaction.RegistrationTransactionTest.test_signature_callback_cannot_change_reviewed_prose
```

移除围栏外字节比较后，`test_signature_callback_cannot_change_reviewed_prose` 收到空 findings，期望 `E_CAPABILITY /confirmation/capability_ref`。已恢复字节比较。

### P2-1 · 恢复多条目注册表重建覆盖

在临时根真实登记两张图，其中第一张登记两版。两项重建测试均删去序列中间项，逐字节比较整个索引，并精确核对其余条目与顺序。测试见 [恢复中间项](../../../tests/test_drawing_registry_rebuild.py#L129) 和 [重复重建](../../../tests/test_drawing_registry_rebuild.py#L153)。

```powershell
python -X utf8 -B -m unittest tests.test_drawing_registry_rebuild.RegistryRebuildTest.test_rebuild_restores_a_missing_entry tests.test_drawing_registry_rebuild.RegistryRebuildTest.test_two_rebuilds_are_byte_identical
```

临时反转重建返回顺序后，`test_rebuild_restores_a_missing_entry` 和 `test_two_rebuilds_are_byte_identical` 均在完整索引字节比对处失败。已恢复账本序。

## 回归结果

套件根据仓库实际模块名展开。督导用仓外临时副本复跑，并比较完整的 FAIL/ERROR 标签，包括子测试标签。

| 套件 | 结果 |
| --- | --- |
| `test_registration_transaction test_registration_r4 test_document_registration_cutover test_arch_register test_prd_registration test_prd_register test_prd_register_review_gate` | 102 OK |
| `test_drawing_amend test_drawing_lifecycle test_drawing_lifecycle_e2e test_drawing_registry_rebuild test_drawing_archive test_drawing_reopen test_drawing_arch_pin` | 110 OK |
| `test_milestones test_milestones_confirm test_milestones_propose_prd test_milestone_arch_gate` | 50 OK |
| `test_m10_grant` | 23 OK |
| `test_supervisor_queue test_supervisor_wake test_supervisor_loop test_supervisor_converge test_supervisor_judge test_supervisor_lease_guard test_supervisor_preview test_supervisor_handover` | 131 例，26F+2E。28 个标签与 `run/toolfix-b9-r3b/supervisor/E1-head.out` 逐条同序一致。 |

督导首次运行额外出现 `test_f06_registry_corruption_isolated_with_restore_control` 一条失败。源码未针对该例改动，隔离复跑中该例通过。

- `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` 退出 0，报告了 planned 模块已落盘和预算未校准两项告警。
- `python -X utf8 -m codist.drawing check drawings/DRW-0056.md --stage full --root .` 输出 `pass`。
- `git diff --check` 退出 0，指定禁写路径的 Git 状态为空。Git 操作仅用于读取和核对。
- `supervisor_queue.py` 399 → 392 行，`drawing.py` 1655 → 1651 行。`registration_transaction.py` 218 行，`ledger_core.py` 1102 行，均通过 ARCH 行数检查。

STATUS: done
