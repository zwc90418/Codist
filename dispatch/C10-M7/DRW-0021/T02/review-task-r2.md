# 独立复审：DRW-0021/T02 r2（修 r1 的 P1/P2）

只读复审。不跑测试套件、不写 Git、不改文件。先读 `codex-review-r1.md`；逐条核对 6 条 P1 与 2 条 P2 是否真的修复，再找新问题。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/submit.py`（568 行）
- `tests/test_worker_contract.py` 的 `Lifecycle` / `Submit`
- `dispatch/DRW-0021/T02/receipt.md`、`run/r2-*`、`run/r3-*`
- `src/codist/worker_config.py`、`src/codist/doctor.py` 的层接缝

## 逐条验收

1. **P1-1**：worker 自述 findings 的 `closed/fixed/resolved` 是否仍能洗掉 P2？看 `_findings` 的可信/不可信分支与 `_required_p2` 集合来源；测试是否覆盖 `status=closed` 的外部 finding。
2. **P1-2**：移交键是否含 `report_sha256` + 每条 `finding_sha256` + artifact/summary；同 id 不同内容/不同报告是否不能复用旧接收；债表行是否仍只按 id 放行。
3. **P1-3**：`accept_p2` 是否用督导 rows 的 owner/due 写表；`_require_p2` 是否不再要求 owner/due 与 worker 申请逐字相等；测试是否覆盖改派。
4. **P1-4**：worker 调 `accept_p2`、worker append `note.closed` 是否都拒且无副作用。
5. **P1-5**：PRD 前序是否从账本 `dispatch.ended` 推导，不再读 `submission.completed`；`begin_code_review` / `accept_code` 是否只认 `review.requested`，不认自报 `status`；测试是否先写历史事件。
6. **P1-6**：`report_path` 是否强制在 `reviews/` 下、读盘字节、`report_sha256` 与收据对齐；换报告文件是否拒。
7. **P1-7**：`confirmation.submission_sha256` 是否绑 artifact+report；`sign` 是否只改 confirmation；`register_submission` 是否重算核对。
8. **P2-1**：`_receipt` 是否真的把缺收据/配置摘要交给 `worker_receipt.require_receipt_for_submit`；测试是否用 monkeypatch 证明。
9. **P2-2**：arch 单阶段、management 并列、requirements discussion 成功路径是否都过提交门。

## 新问题重点

- `report_path` 读盘后是否仍可能被 TOCTOU 换掉（读一次算 hash，后续不再读）？
- `_required_p2` 是否可能把已 `waived` 的 P2 又要求一次？
- `accept_p2` 写表后若 `note.closed` 追加失败，债表是否留下半状态？顺序与锁是否足够？
- `review.requested` 的 payload 是否满足 `ledger_shapes` 与 `ledger_core` 的深校验？
- `begin_code_review` 的幂等是否只按 `(review_id, dispatch_id)`，会不会复用到别的提交。

## 输出

P0/P1/P2 + 文件行号 + 判据；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
