# C10-M7 · DRW-0020/T04 r2 复审

只复核 r1 的两条 P1：

1. `require_receipt_for_submit` 是否用 `dispatch.started` 的实际 `group_id` / 提示词 / 类型 md 哈希对照收据 `config`；摘要相同但实际组不同是否拒；
2. `not_applicable` 是否只在讨论阶段允许；非讨论阶段同改 `stage` 后是否拒；
3. 原有字段闭集、序列化、`at`、`pending` 语义未回退。

读 `worker_receipt.py`、`tests/test_worker_contract.py` Receipt、T04 receipt。只读、不跑套件、不改文件。结论 `dispatch/C10-M7/T04/codex-review-r2.md`，最后 `REVIEW: pass|block`。
