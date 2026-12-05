**r3 仍阻塞在 P1-2。** 新字段已通过生产入口写入账本，但 `fields` 也能覆盖原本只能由 `spec` 决定的字段。

- **P1-2 未关闭。** `Types.test_c3` 和 `PromptDocs` 已经由 `dispatch.request(..., fields=...)` 写入真实账本。省略 `fields` 时，旧 payload 的字段、顺序和指纹输入均不变；传入新字段时，它们都参与指纹计算。阻塞点是 `base.update(fields or {})` 允许覆盖 `dispatch_id`，而事件的 `object.id` 仍取自 `spec.dispatch_id`，同一条记录因此可以出现两个派发 ID。应将 `fields` 限定为五个已登记的可选键，并补一条经 `request` 调用、断言覆盖被拒且账本未追加的用例。[字段合并](F:/codist/src/codist/dispatch.py:202) · [事件写入](F:/codist/src/codist/dispatch.py:352) · [测试入口](F:/codist/tests/test_worker_contract.py:523)
- **P1-1 已关闭。** 新用例先验证旧无 worker 能力夹具兼容，再从完整施工根分别删除 `worker/` 和 PRD skill。两次都调用真实 `doctor.check_skills`，并断言 `E_DOCTOR_MISSING` 指向实际缺失路径。[缺失配置用例](F:/codist/tests/test_worker_contract.py:465)
- **P2 已关闭。** 第二次派发后，c2 从第一条事件指向的提示词文件重读内联字节，重算 SHA-256，断言它等于旧 payload 的摘要且不同于新摘要。两次实测值均已列入收据，与快照日志一致。[历史字节断言](F:/codist/tests/test_worker_contract.py:584) · [收据](F:/codist/dispatch/C10-M7/T01/receipt.md:97) · [快照日志](F:/codist/dispatch/C10-M7/T01/run/17-r3-snapshots.out:4)

本次仅做静态复审，未跑套件。工作区只读，`dispatch/C10-M7/T01/codex-review-r3.md` 无法写入，本回复即报告正文。

REVIEW: block