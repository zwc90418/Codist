STATUS: done

# failed 终态裁决恢复修复报告

> 本报告只描述 supervisor 失败终态恢复链修复；不声称 DRW-0065/T01 已验收。

## 1. 根因

- dispatch `D-bf23da5d16e84cbb9f9941ea1fcdb99e` / run `ebd8c37b3cac43739aeaab9e60a03da4` 以 `terminal_state=failed` 结束。
- wake packet 明确给出 `inspect / repair / continue`，但 `terminal_resume`、`fold_terminal_disposition`、`validate_terminal_envelope` 与 `paused_disposition` 只接受 `propose_pending`。
- 因此 failed 终态无法形成合法 `proposal.decided`；归档 wake 后重启仍重新发布同一 failed wake，形成死循环。

## 2. 实际改动

- `src/codist/supervisor_resume.py`
  - 新增 `RESUMABLE_TERMINALS = {propose_pending, failed}`。
  - 终态折叠、envelope 校验和 paused disposition 统一使用该闭集。
  - proposal id、证据路径/SHA-256/file-id、租约、幂等 journal、因果与收敛门逻辑不变。
- `src/codist/supervisor_wake.py`
  - `_terminal` 对 `failed` 也计算显式 disposition；只有合法批准后才允许 successor dispatch。
  - 非字符串 `terminal_state` 归一为 `channel_failure`，避免畸形账本值触发 TypeError。
- `src/codist/supervisor_converge.py`
  - `terminal_resume` 批准前预检 `ConvergenceAuthorityGate.evaluate_task`；达到 K 或不满足重派条件时记录 convergence_block 拒绝并发布对应 wake，不产生“已批准但实际禁止重派”的矛盾权威状态。
  - 文件保持 412 行棘轮基线。
- `tests/test_supervisor_resume.py`
  - 新增真实形状的 failed envelope 夹具，覆盖 `failed wake → terminal_resume(continue) → successor dispatch`。
  - 验证 wake 的 `dispatch_id` / `proposal_id` 与账本坐标一致。
  - 覆盖 K=1 拒绝、默认 K=2 允许、畸形 list/dict 终态、envelope 与 ledger 终态双向不一致拒绝。
  - 覆盖 pending journal 唤醒冲突后同 key 重试、post-intervention auto-block 事件落账、永久 blocked-round 在批准前与批准后两种时序下的重派拒绝。
  - 验证旧 dispatch 字节不变、未发生 task.completed/task.accepted。

## 3. 验证结果

- `tests.test_supervisor_resume` + `tests.test_supervisor_converge`：81 tests，全部通过。
- `git diff --check`：通过。
- `tests.test_supervisor_wake` 的 `E_REVIEW_RECORD_STALE` 失败在主工作树未修改基线同样复现，非本修复引入。

## 4. 边界

- 未手改账本、租约、队列、活动 pin 或 wake packet。
- 未接受 DRW-0065/T01，未合并 PR #3，未恢复 DRW-0064/T01。
- 本修复只开放 `failed` 的显式裁决入口，不自动忽略失败，也不降低 K 轮收敛门。
