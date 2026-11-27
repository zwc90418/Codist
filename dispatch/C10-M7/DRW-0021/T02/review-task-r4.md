# 独立复审：DRW-0021/T02 r5

只读复审。不跑测试套件、不写 Git、不改文件。先读 `codex-review-r3.md`，逐条核对 2 条 P1 与 1 条 P2，再找新问题。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/submit.py`（659 行）
- `tests/test_worker_contract.py` 的 `Lifecycle` / `Submit`（44 项）
- `dispatch/DRW-0021/T02/receipt.md` 的 r5 节与 `run/r5-*`

## 逐条验收

1. **P1-1 豁免授权**：报告 finding / finding 自带 / 债表行的 `waiver` 是否都要求 `authorization` 匹配 `review_debt.WAIVER_AUTHORIZATION` 且 `expires_at` 有效未过期；缺授权或过期是否仍阻塞 P0/P1、仍要求 P2 申请。
2. **P1-2 裁决版本**：`report_path` 是否规范化为同一 scope；`finding.adjudicated` 是否要求 `payload.review_id == 规范化路径`、`event.at >= report.at`、verdict 可关闭；新报告沿用旧裁决是否失效；`reviews/./x` 与 `reviews/x` 是否一致。
3. **P2-1 rows 持久化**：`note.closed.payload.reason` 是否保存督导 rows 的稳定 JSON；重试是否按保存值恢复、改值拒绝；旧事件（只存路径）是否被拒或不可信；两边齐全是否不增事件。

## 新问题重点

- `_valid_waiver` 是否与 `review_debt.waiver_active` 的边界一致（到期时刻、时区、授权格式）；
- 裁决 `event.at` 比较是否用了报告 `at` 的同一时区解析，字符串比较是否会误判；
- `payload.reason` 存 JSON 是否可能超长或形状不符合 `note.closed` 的既有消费者；
- `accept_p2` 从旧事件恢复 rows 时，是否会把不可信/历史 reason 当 rows；
- 报告 `at` 缺失时是否确实拒绝 argued 的放行。

## 输出

P0/P1/P2 + 文件行号 + 判据；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
