**C4-r7：两条时钟门 P1 已修复，定向验收仍阻塞。**

- 清单现在双向计数：`1/1`、`2/2` 放行；`1/2` 拒绝并指向 `/clock-allowlist/1`，`0/2` 拒绝并指出两条未消费登记。函数内的同名导入也不再掩盖模块级时钟调用。证据见 `dispatch/C4/run/05-clock-scan.out:23`。
- 真实 `arch check` 退 `0`，`--placeholder` 只报 `E_PLACEHOLDER_MISSING`。闭包仍为 71 个模块，11 条原登记全部放行，rev21 全部过期。49 个旧负例及推进门探针均通过；候选和允许清单未改。
- 定向测试 315 项，313 通过、2 失败：`tests/test_arch_v4_gates.py:212` 在移除时钟调用后仍保留旧登记；`tests/test_arch_impact_diff.py:58` 的差异夹具多移除了 8 个模块，与时钟门无关。

收据和四份证据已更新，`dispatch/C4/report-r7.md:3` 标为 `STATUS: blocked`。下一步需授权修正这两处范围外夹具，保留原断言，再复跑定向验收。