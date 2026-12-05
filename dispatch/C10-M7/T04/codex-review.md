T04 复审阻断。`require_receipt_for_submit` 确实直接判定提交请求，但会放行两类坏收据。

- **P1 · 收据可以记错实际使用的配置。** `config_digest` 会与 `requested` 比较，也会从收据自身的三个字段重算。但若 `started.payload.group_id` 记录的实际组与收据不同，当前判定仍会放行，因为它从 `started` 只核对派发 ID 和时间。应对照事件中已记录的组、提示词和类型 md 哈希，并补一条“摘要相同、实际组不同”的拒绝用例。[配置校验](F:/codist/src/codist/worker_receipt.py:158) · [事件校验](F:/codist/src/codist/worker_receipt.py:121)
- **P1 · 非讨论阶段可以使用 `not_applicable`。** `_check_review` 只看 `worker_type` 和 `artifact.kind`。以讨论夹具为例，把收据和 `requested` 的 `stage` 同时改为 `prd`，其余字段保持原值，提交判定仍会放行。应按阶段检查讨论豁免，并将此例加入 `test_c4`。[三态校验](F:/codist/src/codist/worker_receipt.py:78) · [提交用例](F:/codist/tests/test_worker_contract.py:1291)

顶层 11 个键闭集、顶层缺键逐项列出、未知键拒绝均有实现。序列化递归排序，`at` 与结束事件逐字核对，现有日志记录两次输出的 1075 字节完全相同。代码 `pending` 要求调用方提供严格布尔值 `first_submission=True`，首次提交历史的核实归 DRW-0021。[序列化证据](F:/codist/dispatch/C10-M7/T04/run/06-serialization.out:1) · [首次提交边界](F:/codist/src/codist/worker_receipt.py:203)

本次仅做只读审查，未跑套件或写入评审文件。Git 暂存区为空，未见注册图纸或账本数据变更。共享工作树中的其他源码差异无法仅凭当前快照归责于 T04。

REVIEW: block