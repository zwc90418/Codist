fail

P0 ×1、P1 ×3、P2 ×1。ARCH 代签的有效收据与缺收据正反例均成立。图纸三条历史 `--now` 反例也已关闭。阻断项包括 ARCH 共用入口仍可跳过收据门，以及图纸 `amend --apply` 会误拒有效候选。

### P0

- **ARCH 共用入口仍可在无收据时进入写入分支。** CLI 和督导均已改用 `_commit_registration`，调用方 `at` 也已移除。但持锁调用该入口时传 `path=None`，会触发 `load_text` 的只读分支，同时跳过语义检查和收据门。纯内存核验得到 `policy_required=True`、`findings=[]`、收据门调用 0 次。其余注册条件满足后，控制流可到达写快照和追加 `arch.registered`。最小修法是在写入口校验必需路径，缺失即返回阻断 finding，并补断言覆盖两个写入点。 [arch_register.py:72](F:/codist/src/codist/arch_register.py:72) · [arch_register.py:407](F:/codist/src/codist/arch_register.py:407) · [arch_register.py:449](F:/codist/src/codist/arch_register.py:449)

### P1

1. **`amend --apply --reason repair` 会用旧版正本核验新版收据。** 首次应用要求候选单独存放，正本仍为基版。收据门却固定读取 `drawings/<id>.md`。纯内存核验中，正本 rev1、候选 rev2 直接得到 `E_REVIEW_RECORD_STALE`。即使 rev2 的正式收据和绑定齐备，也过不了版本比对。最小修法是将锁内复核的候选路径和字节传给收据门，并补一条生效后持有效收据的 `--apply` 成功用例。 [drawing_rituals.py:78](F:/codist/src/codist/drawing_rituals.py:78) · [drawing_arch_pin.py:580](F:/codist/src/codist/drawing_arch_pin.py:580) · [drawing_arch_pin.py:634](F:/codist/src/codist/drawing_arch_pin.py:634)
2. **督导图纸代签仍使用锁前授权。** 督导按 tick 时点选择授权，用该时点签好图纸，随后才进入注册锁。收据门和 `drawing.validated.at` 已共用锁内时点，但授权若在两者之间过期或被撤销，最终确认检查只核 `capability_ref` 非空，仍可登记。最小修法是将图纸签字移入注册锁，按同一 `moment` 复核原授权、签字、验收据和提交。 [supervisor.py:143](F:/codist/src/codist/supervisor.py:143) · [supervisor_queue.py:187](F:/codist/src/codist/supervisor_queue.py:187) · [drawing_schema.py:743](F:/codist/src/codist/drawing_schema.py:743)
3. **图纸校验放宽了冲突日期。** Python 调用方同时提供当前 `now` 和历史 `today` 时，原 `verdict_day(now, today)` 会拒绝冲突。现有 `today or verdict_day(now, None)` 直接采信历史日期，`RUN-DEBT` 可按到期前日期放行。最小修法是保留只读入口的日期一致性检查，写入口从锁内 `moment` 派生债务判定日。 [drawing.py:189](F:/codist/src/codist/drawing.py:189) · [drawing_checks.py:127](F:/codist/src/codist/drawing_checks.py:127) · [drawing_task.py:128](F:/codist/src/codist/drawing_task.py:128)

### P2

- **Windows 图纸代签会改写 CRLF 正文字节。** 新代码读取原始字节并保留 `\r\n`，随后用默认文本模式写临时签稿。内存复核确认，机器块外的原始行尾变为 `\r\r\n`，注册成功后这些字节会进入归档。最小修法是恢复原来的文本读取换行归一化，或显式控制写出换行。上轮交付清单的 P2 已关闭，报告已列入未跟踪的 16 例测试文件。 [supervisor_queue.py:181](F:/codist/src/codist/supervisor_queue.py:181) · [drawing.py:415](F:/codist/src/codist/drawing.py:415) · [report-r2.md:55](F:/codist/dispatch/M10/toolfix-b9/report-r2.md:55)

| 判据 | 结果 | 核对结论 |
|---|---|---|
| M1 | ❌ | 两处生产调用共用入口。有效路径下，生效后使用夹具开关会得到 `E_REVIEW_RECORD_MISSING`，无事件、无快照。空路径旁路仍在。 |
| M2 | ❌ | register、普通 amend repair/scope 的历史 `--now` 三例均拒绝，账本不变、候选 JSON 未落盘。精确重放沿用原事件 `at`。督导图纸签字和授权复核尚未统一到锁内时点。 |
| M3 | ✅ | ARCH 代签只过一次收据门。有效绑定时成功，门的 `now` 等于事件 `at`。缺收据时返回 `BLOCK_CONFIRM_REQUIRED`，无注册事件、无快照。 [正反例断言](F:/codist/tests/test_document_registration_cutover.py:328) |
| M4 | ❌ | 7 项行数预算、禁写集、交付清单、码表同步及 `fix` 均通过。抽查 `arch-fixture-bypass` 与 `drawing-apply-backdate`，均修改并实际加载生产模块副本，得到预期红灯。未见新增异常处理吞掉拒绝。上列行为回归仍在；B18 既有红按督导的 HEAD 对照排除。本轮只读，未重跑套件。 [变异脚本](F:/codist/run/toolfix-b9-r2/mutations.py:55) · [变异结果](F:/codist/run/toolfix-b9-r2/mutations.out:127) |