# C10-M7 · DRW-0021/T02 r4：修 r2 复审的 3 条 P1 与 2 条 P2

只改 `src/codist/submit.py`、`tests/test_worker_contract.py` 的 `Lifecycle`/`Submit` 与本任务夹具；不改图纸/ARCH/根账本，不写 Git。先读 `codex-review-r2.md`。

## P1-A 代码评审请求必须绑定制品

- `_code_review_key` / `_code_review_request` 除了 `(review_id, dispatch_id)`，还必须匹配 `package.artifact.path` 与 `package.artifact.sha256`。
- `begin_code_review` 重试时：同制品 → 返回既有事件；同 `dispatch_id` 但制品路径或摘要不同 → `E_STAGE_SKIP`，不得复用旧请求。
- `accept_code` 必须用当前制品重算并匹配请求里的 artifact；不匹配 → `E_STAGE_SKIP`。
- 补测试：同一 dispatch 先为制品 A 发请求，再换成 B（B 的报告与收据都匹配）→ 拒绝；A 原样重试不增事件。

## P1-B 只认当前报告范围内的处置

- 删除 `_gate_findings` 里对全账 `review_debt.adjudicated_ids` / `unadjudicated_dispute_ids` 的全局使用。
- 报告内 finding 的 `closed/waived` 是评审者事实，可保留；**外部 findings 的 `closed/fixed/resolved/waived` 一律按 open**（P1-1 已有）。
- `argued` 的 finding 只有存在**当前报告范围内**的 `finding.adjudicated` 且 verdict 表示可关闭（`resolved`/`closed`/`accepted`/`dismissed`）才放行；范围以 `payload.review_id == report_path`（或事件 object 与 finding id 相同且 `payload.review_id == report_path`）为准。否则 `E_SUBMIT_DISPUTED`。
- 补测试：另一份评审对同名 fid 的 `finding.resolved` / `finding.adjudicated` 不能清当前 P1；当前报告范围内的 `finding.adjudicated` 才可清。

## P1-C 失败派发不得 completed/reviewing/accepted

- 新增 `_require_success(events, dispatch_id)`：`dispatch.ended.payload.outcome == "returned"` 且 `exit_code == 0`；否则 `E_STAGE_SKIP`。
- `_receipt`（或所有提交入口）在生命周期齐全后调用它；讨论、PRD、代码 completed 都适用。
- 补测试：`dispatch.ended{outcome:"timeout"}` 或 `exit_code != 0` 的代码派发不能 `accept_code` 成 completed；讨论派发失败也不能作为 PRD 前序。

## P2-A P2 接收的半落账窗口

- `accept_p2` 改为可重试的幂等顺序：若已有 `note.closed` 但债表行缺失，补写行；若行已在但缺 note，补 note；两者都在则直接返回。补一条「接收后删掉债表行，再调 accept_p2 会补回」的测试。
- 不要在 note 已存在时跳过债表一致性检查。

## P2-B 已生效的 P2 豁免不再要求移交

- `_required_p2` 先从必交集合中扣除：
  - 报告 finding 里 `status=="waived"` 且 waiver 有效（沿用 `review_debt.waiver_active` 或等价校验）；
  - 债表中 `status=="waived"` 且 waiver 有效的行。
- 补测试：报告内 P2 已有效豁免 → 不要求 `p2_requests`；债表行已 waived → 不要求。

## 验证

```
py -m unittest tests.test_worker_contract.Lifecycle
py -m unittest tests.test_worker_contract.Submit
py -m unittest tests.test_worker_contract.Lifecycle.test_c1   # … c7
py -m unittest tests.test_worker_contract.Submit.test_c1      # … c11
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T02/receipt.md` 追加「r4」一节：逐条 P1/P2 修复点、新增测试、re-red 证据、artifact 绑定与 scoped adjudication 的前后值。保留 r1/r2/r3 历史。日志追加到 `run/`。

最后一行 `STATUS: done` 或 `STATUS: blocked`。
