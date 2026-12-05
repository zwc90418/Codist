整体 **accept**。DRW-0054 / T01 / revision 1 本轮的两条 P1 和一条 P2 均可关闭。以下结论来自只读源码、测试与回执；未修改文件，未运行测试或变异测试。

1. **B — pass。** `src/codist/supervisor_judge.py:384` 的守卫在唯一的 resident 状态写入 `src/codist/supervisor_judge.py:387` **之前**。同一 activation 内，`accepted → repairing → blocked → unblocked{reviewing}` 的后三个事件逐个被跳过；`skipped`、`resumed`、`blocked` 的不同载荷也绕不过该守卫。X 最终仍是 `accepted`，其 attempt 被判为 `RETIRED`，不能再次验收（`src/codist/supervisor_judge.py:411`）。新 activation 会清除旧 completion 和候选；旧请求即使随后才返回，也过不了请求序号必须晚于 activation 的检查（`src/codist/supervisor_judge.py:375`、`src/codist/supervisor_judge.py:388`、`src/codist/supervisor_judge.py:409`）。
   **反向判据：**按 `tests/test_m10_dispatch_wiring.py:550` 的实际顺序，删除 `:384` 后，变红的是**后两个**子例，不是前两个：两条经过 `blocked` 的路径都能回到 `reviewing`，使 `tests/test_m10_dispatch_wiring.py:568` 的验收计数从 1 变 2；直接 `unblocked` 仍被源状态检查挡住。回执正文对此写得正确。

2. **C — pass。** `src/codist/supervisor_wake.py:127` 新增的豁免只比较**句柄持有的 dispatch ID**，不按 target 或 worker 类型扩大豁免。原过滤仍在：`None`／`dsh` 通道和未退役 resident 跳过这条拒绝检查；非 worker 在 `src/codist/supervisor_wake.py:128` 跳过。其他本地在飞 worker 仅在无 owner 或 owner 已退役时被拒。预算恢复仍只在无句柄时进入（`src/codist/supervisor_wake.py:122`）；有句柄且无拒绝时，仍先查该句柄信号，再 poll，由 poll 检查自身预算（`src/codist/supervisor_wake.py:131`、`src/codist/supervisor_wake.py:229`）。
   **幂等与反向判据：**`tests/test_m10_dispatch_wiring.py:681` 先断言 X 未退役时为 `in_flight`；退役后，`tests/test_m10_dispatch_wiring.py:697` 起断言 `wake → paused`、仅一包一条拒绝、零消费，且日志、信封、账本不变。已有包在 `src/codist/supervisor_wake.py:117` 优先分流；持续返回 `paused` 不等于每 tick 再调用 `pause()`。把 `:131` 快路径移回对账之前，活句柄子例会在第一次预期 `wake` 时得到 `in_flight`。

3. **P2 — pass。** `tests/test_m10_dispatch_wiring.py:614` 断言的是合法 `blocked → unblocked(to=reviewing)` 后的 **resident 折叠值**，不是把 tick 返回的 `reviewing` 当作前态。随后再次追加 `blocked`，`tests/test_m10_dispatch_wiring.py:616` 立即断言折叠值为 `blocked`。生产代码没有单独的「允许 reviewing」行可删；等价反向变异是让 `src/codist/supervisor_judge.py:384` 也拒绝 `reviewing → blocked`。这样 `:616` 会直接得到 `reviewing` 而变红，不必等到最终验收。

4. **容量与语义 — pass。** 用 PowerShell 物理行数与 `rg -n` 末行号交叉核得：`src/codist/supervisor_judge.py:706`、`src/codist/supervisor_wake.py:400` 均为文件末行；`_tick` 从 `src/codist/supervisor_wake.py:116` 到第 169 行，下一方法始于 `src/codist/supervisor_wake.py:170`，两种算法均为 **54 行**。逐分支看，已有包优先、无句柄先恢复预算、有句柄先查信号再 poll、合法解封和正常 `reviewing → blocked` 均保留。行为变化限于本轮要求的两处：锁住已验收状态，以及让其他本地在飞 worker 的拒绝先于活句柄快路径。无需新起文件或改机制。

**未关闭清单：P0 无；P1 无；P2 无。**