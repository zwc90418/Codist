# 独立复审：DRW-0021/T05 r2

只读复审。先读 `codex-review.md`，核对 2 条 P1 与 2 条 P2 是否修复。**只报**会让 AC-177 失败或让教学债绕过清零的 P0/P1；纯加固列 P2。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/teaching.py`、`src/codist/closure.py`
- `tests/test_worker_contract.py` 的 `Teaching`
- `dispatch/DRW-0021/T05/receipt.md` r2 节、`run/r2-*`、`dispatch/C10-M7/RUN10.json`

## 核对

1. 教学债 `waived` 是否要求 `authorization` 匹配、`expires_at` 未过期；过期/缺授权是否 gap；`now` 是否由 closure 透传。
2. `baseline=false` 是否要求 `previous_run != run_id`；同 run 两份计数是否拒。
3. 缺 owner/due/status 是否 `E_REVIEW_DEBT_SHAPE`。
4. RUN10 基线是否引用真实 `f64c9d1` 记录，而不是测试夹具。
5. M6 夹具仍 0；教学 gap 只进 findings/gaps。
