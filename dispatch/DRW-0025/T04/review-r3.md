**CP-1 结论**
- 已修好。`src/codist/supervisor_queue.py:195` 使用 `rsplit(":", 1)`，用途从最后一个冒号后提取，不再被时刻中的冒号截断。
- 代码断言确认：带时刻来源的 `design confirmation` 正例推进至 `milestones`，并保留完整 `capability_ref`（`tests/test_supervisor_queue.py:324`–`334`；证据 `run/19-cp1-timestamped-grant.out`）。
- 同对象同版本的 `ratchet` 授权仍被拒绝并保持阻断（`tests/test_supervisor_queue.py:336`–`339`；证据 `run/20-cp1-ratchet-rejected.out`）。
- CP-1 不构成遗留问题。

**L4 判定**
- 处置成立。`src/codist/ledger_view.py:15` 当前明确只支持 L1/L2，没有可直接生成正式 L4 的实现入口；施工方未伪造 `l4`。
- 收口包明确写入 `missing_projection: REQ-169`，且断言包内不含 `l4`（`src/codist/supervisor_queue.py:217`–`223`、`tests/test_supervisor_queue.py:394`–`401`）。
- `dispatch/DRW-0025/T04/known-risks.md:10`–`17` 已登记 `R2-L4`，包含 AC-199/c5 与 REQ-173 影响、正式 L4 接入并完成对比的解除条件、owner、`due: 2026-12-31`，并要求 M9 收口评审正面回答或由 operator 显式接受。
- 因而该缺口已显式登记并阻断正式 c5/收口确认；本轮按要求记为 `spec-gap`，不计入实现侧 P1/P2。

{"verdict":"pass-with-notes","p0":0,"p1":0,"p2":0,"p3":0}