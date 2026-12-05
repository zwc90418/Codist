# C10-M7 · DRW-0021/T02 r7：修 r5 复审的 2 条 P1

只改 `src/codist/submit.py` 与 `tests/test_worker_contract.py` 的 `Submit`；不改其他文件、不写 Git。先读 `codex-review-r5.md`。

## P1-1 争议 scope 大小写

- `review.py` 的正式 `argue` 用 `casefold()` 认同一评审；提交门的 scope 匹配也必须 `casefold()`。
- `reviews/ARCH.JSON`、`arch.json`、`ARCH` 与 `reviews/arch.json` 必须同 scope。
- 补测试：`ARCH.JSON` 上的未决争议阻塞 `reviews/arch.json` 的提交；对应小写裁决放行。

## P1-2 外部 finding 不得借用报告裁决

- 只有**报告内 finding** 可以被当前报告的 `finding.adjudicated` 关闭；`submission["findings"]`（外部/worker 自述）无论 `status` 是 `argued`、`closed` 还是其他，都不得因报告裁决变成 closed。
- 外部 finding 的 `argued` 一律保持 open，由 `review_checks.gates` 按 open 处理；有同 fid 的报告裁决也不能清它。
- 补测试：外部 P1 `status="argued"` + 报告内同 fid 的合法裁决 → 仍 `E_SUBMIT_OPEN_FINDING`（或 `E_SUBMIT_DISPUTED`，按实现既有码）；报告内 finding 同场景可按裁决关闭。

## 验证

```
py -m unittest tests.test_worker_contract.Lifecycle
py -m unittest tests.test_worker_contract.Submit
py -m unittest tests.test_worker_contract.Submit.test_c1   # … c11
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T02/receipt.md` 追加「r7」一节：casefold scope、外部 finding 不借裁决、新增测试与 re-red 证据。保留 r1–r6。日志追加到 `run/`。

最后一行 `STATUS: done`。
