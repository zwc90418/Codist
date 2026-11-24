# 独立复审任务：PRD-0001 rev42（r3 的最后一条 P1）

只读评审。不改文件、不跑测试、不写 Git。基线快照 `prd/PRD-0001.rev39.json`。

## 本轮只核三件事

1. **r3 的 P1**：`REQ-179` 是否给出了修轮去重键（`dispatch_id` 为轮键，`dispatch_id ↔ run_id` 映射、
   同一 `dispatch_id` 下 `review.received` 与 `run_id` 信封只计 1 次、不同 `dispatch_id` 才 +1、介入后重置），
   且 `AC-205` c5 用"同键双证据计 1 / 异键下一轮计 2 / 介入后重置"断言。代码事实：`run_id` 每次生成 uuid4
   （`src/codist/worker.py:195`），与 `dispatch_id` 不同值。
2. **零改动**：除 `REQ-172…181` / `AC-198…207` 与 `revision`、版本记录外，与基线快照逐项相同。
3. **无新冲突**：改后的 `REQ-179`/`AC-205` 是否与 `REQ-08/39/139` 冲突；`criterion` 的 `cN` 与 `cases` id 是否一一对应。

## 输出

```json
{
  "verdict": "pass | pass-with-notes | fail",
  "previous_findings": [{"item": "r3-P1", "status": "fixed|partially-fixed|not-fixed", "evidence": "<一句话>"}],
  "findings": [{"severity": "P0|P1|P2", "path": "...", "message": "...", "fix": "..."}],
  "notes": []
}
```

最后一行 `VERDICT: <pass|pass-with-notes|fail> P0=<n> P1=<n> P2=<n>`。只报真看到的。
