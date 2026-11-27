# C10-M7 · DRW-0020/T05 独立复审

T05 实现 REQ-149 / REQ-151 / AC-174 / AC-176：四类 worker 可发事件表、`require_role`、`self_review_scope`、越权 `capability.denied`、报告内容哈希、review.waived 边界。请只读审查。

## 要读

- `drawings/DRW-0020.md` §3 T05、§4、§5.2
- PRD REQ-149 / REQ-151、AC-174 / AC-176
- `src/codist/worker_runtime.py`
- `tests/test_worker_contract.py` 的 `Authority` / `SelfReview`
- `tests/fixtures/worker/authority/`
- T05 `receipt.md`、`run/`

## 重点

1. 四类可发事件表是否唯一、按类型细分；未知类型默认拒；越权是否写 `capability.denied`（真账本/真实函数，不是 mock）。
2. `require_role` 是否覆盖 prd.registered / drawing.amended / review.waived / 非 current 任务 / worker 写 coverage 最终判定；草稿/候选判定允许。
3. `self_review_scope`：选组、改报告、waive 是否按配置/督导边界；报告字节哈希与 confirmation 重签不 stale。
4. 是否只按角色一刀切、是否漏留痕、是否用 mtime/长度代替内容哈希。
5. 未授权文件/改注册图纸账本/Git。

边界：只读、不跑套件、不改文件；`arch check` 红由 rev25 处理。结论 `dispatch/C10-M7/T05/codex-review.md`，最后 `REVIEW: pass|block`。
