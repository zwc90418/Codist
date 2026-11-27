# 独立复审：DRW-0021/T02 r4

只读复审。不跑测试套件、不写 Git、不改文件。先读 `codex-review-r2.md`，逐条核对 r2 的 3 条 P1 与 2 条 P2，再找新问题。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/submit.py`（617 行）
- `tests/test_worker_contract.py` 的 `Lifecycle` / `Submit`（39 项）
- `dispatch/DRW-0021/T02/receipt.md` 的 r4 节与 `run/r4-*`

## 逐条验收

1. **P1-A 代码评审请求绑制品**：`_code_review_request` 是否同时匹配 `package.artifact.path` 与 `sha256`；同 dispatch 换制品是否 `E_STAGE_SKIP`；原样重试是否不增事件；`accept_code` 是否用当前制品重算。
2. **P1-B 处置范围**：是否删除全账 `adjudicated_ids`；外部 findings 的 `closed/fixed/resolved/waived` 是否一律按 open；`argued` 是否只认 `payload.review_id == report_path` 且 verdict 允许关闭；另一份评审的同名处置是否无效。
3. **P1-C 失败派发**：`_require_success` 是否检查 `dispatch.ended.payload.outcome == "returned"` 且 `exit_code == 0`；讨论前序与代码 completed/reviewing/accepted 是否都经过它。
4. **P2-A 半落账**：`accept_p2` 在 note 已存在但债表行缺失时是否补行；行已存在时是否补 note；重试是否幂等。
5. **P2-B 有效豁免**：报告 finding 或债表行 `status=waived` 且 waiver 有效时，`_required_p2` 是否不再要求申请。

## 新问题重点

- `_require_success` 是否误伤历史 `dispatch.ended` 的 `exit_code` 缺失/legacy 口径；
- `_code_review_request` 的 artifact 匹配是否可能被 `package.artifact` 缺失或旧事件绕过；
- `finding.adjudicated` 的 verdict 闭集是否完整，是否可能用任意字符串清掉 P1；
- `accept_p2` 在 note 已存在但债表行内容冲突时是否仍拒绝；
- 豁免扣除是否会把 `waived` 但已过期的 waiver 也扣掉。

## 输出

P0/P1/P2 + 文件行号 + 判据；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
