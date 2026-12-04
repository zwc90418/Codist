fail

**M1、M3、M6 未通过。** 四类事件的裸 `append` 拒绝和旧链尾拒绝均有通过记录，但许可仍可在生产模块内脱离收据签发。`amend --apply` 误读旧正本的问题已修，授权撤销与精确重放仍有缺口。

### P0

1. **许可签发没有绑定收据核验。** `_append_with_permit` 接收账本、链尾和待写参数，自行设置账本认可的许可。它不接收核验结果，也不检查活动事务。现有夹具直接调用它，已经证明这条调用链无需经过 `tx.verify_receipt`。实例、链尾和一次性检查只约束许可的使用，无法证明许可的来源。最小修法是让持锁事务在核验成功后独占签发能力，移除独立签发入口，让测试夹具从临时历史快照装载事件。[registration_transaction.py:39](F:/codist/src/codist/registration_transaction.py:39) · [ledger_store.py:259](F:/codist/src/codist/ledger_store.py:259) · [registration_support.py:17](F:/codist/tests/registration_support.py:17)

2. **合法收据没有锁定最终事件的完整 payload。** `verify_receipt` 只保存 `(kind, id, revision, digest)`。`tx.append` 用信封的 `object.id/rev` 和 payload 的主摘要核对，未比较 payload 自身的 `drawing_id/revision`、`task_ids` 或 `json_hash`。因此，同一份批准可以对应与候选矛盾的注册事实。下游督导直接按 payload 建图纸索引。最小修法是从已核候选派生并冻结规范事件，绑定完整 payload 和授权来源，提交时只消费该事件。[registration_transaction.py:159](F:/codist/src/codist/registration_transaction.py:159) · [registration_transaction.py:168](F:/codist/src/codist/registration_transaction.py:168) · [supervisor_queue.py:124](F:/codist/src/codist/supervisor_queue.py:124)

### P1

1. **图纸事务把生效前是否需要旧收据交给调用者决定。** 正常图纸入口会根据 schema、ARCH pin 和采用事件计算 `legacy_required`，事务却直接信任传入值。已采用 ARCH、仍处于正式收据切点前的图纸，可以在事务接口丢掉本应执行的旧门。最小修法是由事务用本次已解析的机器块和锁内事件计算该条件，调用方只能要求更严格的检查。[drawing_arch_pin.py:505](F:/codist/src/codist/drawing_arch_pin.py:505) · [registration_transaction.py:149](F:/codist/src/codist/registration_transaction.py:149)

2. **督导代签漏认已有的撤销格式。** 权威授权投影识别 `grant.recorded#N`，且精确引用优先于 `cause_seq`。新增的 `_revokes_grant` 没有这条规则。历史撤销仅以该格式指向原 grant 时，锁内复核仍可能选中已撤销授权，影响图纸、PLAN 和 ARCH 代签。最小修法是复用 `grant.project_grants` 的撤销结果，并把既有的旧格式测试接到代签入口。[supervisor_queue.py:230](F:/codist/src/codist/supervisor_queue.py:230) · [grant.py:50](F:/codist/src/codist/grant.py:50) · [test_m10_grant.py:323](F:/codist/tests/test_m10_grant.py:323)

3. **已完整完成的 `amend --apply` 在授权过期后不能精确重放。** `_preflight` 先按当前时点要求 repair grant 有效，随后才识别同一注册、归档、正本和两条激活事件。即使所有字节一致、无需新写，也会先返回 `E_CAPABILITY`。现有 G5 在同一有效期内重复执行，覆盖不到这一条件。最小修法是先在锁内核实完整重放并返回原事实，仅对仍需新增的动作核当前授权。[drawing_rituals.py:141](F:/codist/src/codist/drawing_rituals.py:141) · [drawing_rituals.py:230](F:/codist/src/codist/drawing_rituals.py:230) · [test_registration_r4.py:195](F:/codist/tests/test_registration_r4.py:195)

4. **图纸签后归档与受评原文的派生关系由回调自证。** `check_file(sign=...)` 接受回调返回的整份归档字节和 grant 序号。收据核对原文，归档采用回调结果，两者只经不含正文和 `confirmation` 的机器块摘要关联。这样，围栏外正文变化也能被记为签名派生，后续历史核验还会信任事件中的双摘要。最小修法是由事务调用受控签署器，并在登记双摘要前校验围栏外字节相同、签署授权与 `cause_seq` 一致。[drawing.py:367](F:/codist/src/codist/drawing.py:367) · [drawing_rituals.py:101](F:/codist/src/codist/drawing_rituals.py:101) · [drawing_archive.py:14](F:/codist/src/codist/drawing_archive.py:14)

### P2

1. **注册表重建测试缩小了既有断言的覆盖范围。** 原夹具复制已有账本和全部图纸版本，现夹具只注册一张 rev1。于是“删除一项再恢复”和“两次重建字节一致”都从多条索引退化为空索引恢复单条，丢掉其他条目或打乱顺序的回归可能通过。最小修法是在临时根登记至少两张图、其中一张两版，删除中间项后逐字节核对完整索引。[test_drawing_registry_rebuild.py:62](F:/codist/tests/test_drawing_registry_rebuild.py:62) · [test_drawing_registry_rebuild.py:145](F:/codist/tests/test_drawing_registry_rebuild.py:145) · [change_support.py:259](F:/codist/tests/change_support.py:259)

本次只读核对的范围为 **89 个已跟踪文件（+918/−665）及 5 个未跟踪文件**。`tests/` 下共 72 个变更文件，其中 71 个是 Python 文件。对 67 个已跟踪测试 Python 文件做 AST 对照，52 个在还原夹具调用后与 HEAD 一致，覆盖图纸生命周期、关图 CLI、ARCH 影响门、注册表检查和声明检查等文件。指定的 3b/3c、`SealedBytes` 构造点、`.raw` 读点、`attempt_count`、pins 顺序及字节冻结断言未见削弱，cutover 的 16 例仍在。

本轮未重跑套件。核对已有输出，四组分别为 65、206、110、50 OK，督导的 26F+2E 与 HEAD 的 28 条失败标签逐条一致。行数预算和 `git diff HEAD --check` 通过，禁写路径无状态条目。Git 另提示无法枚举根目录下一个临时目录，该目录在指定禁写集之外。

| 判据 | 结果 | 核对结论 |
|---|---|---|
| M1 许可 | ❌ | 裸写返回 `E_CAPABILITY /registration`、链尾变化返回 `E_HEAD_MISMATCH`、换实例及退出事务拒绝均有通过记录。独立签发入口和 payload 绑定缺口仍在。[反例记录](F:/codist/run/toolfix-b9-r3/c03.out:1) |
| M2 夹具 | ✅ | `src/` 未见导入 `tests.*`，夹具写入 `actor.registration_fixture="true"`。其复用的生产签发入口已列为 M1 阻断。 |
| M3 写路径 | ❌ | 正常新写共用锁内 `moment`，apply 已用实际 rev2 候选核收据；代签撤销和授权过期后的精确重放未收口。 |
| M4 B20/B19 | ✅ | 图纸折叠裁决后保留独立收据阻断；计划确认的 hold 门、收据门和事件使用事务时点，历史 `--now` 不能跨切点。[drawing.py:421](F:/codist/src/codist/drawing.py:421) · [milestones.py:805](F:/codist/src/codist/milestones.py:805) |
| M5 两处回退 | ✅ | 三处 `verdict_day` 恢复一致性检查；内置签署器按字节拼接，归档二进制写入，保留围栏外 CRLF 和末行。[supervisor_queue.py:157](F:/codist/src/codist/supervisor_queue.py:157) · [test_registration_transaction.py:168](F:/codist/tests/test_registration_transaction.py:168) |
| M6 无新漏、无削弱 | ❌ | 指定重点断言、预算、禁写集通过；注册表重建的多条目恢复覆盖已缩小。 |