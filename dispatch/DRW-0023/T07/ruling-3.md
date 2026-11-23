# T07 督导裁定：真实派发拿不到会话终态时怎么办（2026-11-23T18:55+08:00）

## 裁定（不回退 M9 边界）

1. **不授权改 `scripts/dispatch_session.py`**。桥接只确认入队是既有事实，不是要修的缺陷。
2. `worker.run` 走真实 DSH 通道时，若适配器返回 `terminal_state_unverifiable`：
   - 该次 run 的终态记为 **`channel_deferred`**，reason 写 `terminal_state_unverifiable`，信封照常落 inbox；
   - **不做禁止写集收尾核查、不声称任务通过、不写 `dispatch.ended` 的成功分支**；
   - 理由：拿不到终态就无法证明「写完了」，此时核查只会漏掉之后的变化——宁可显式 unverifiable。
3. **`AC-187`（禁止写集）用 fake 通道验收**：fake 有确定终态，能在收尾真的逐项核查新增/删除/内容变化三类。
   真实通道那条路径只验「不谎报成功」。
4. 允许改 `src/codist/channel_adapter.py` 与 `tests/test_channel_adapter.py`，仅用于把
   `terminal_state_unverifiable` 作为**一等终态**暴露出来（不新增桥接能力）。

## 为什么

M8 交付的是「通知接缝 + 标准入口」，观测真实会话终态属于 M9 的督导消费侧（REQ-169）。在这里硬修桥接，
等于把 M9 的活提前做进 M8a，还会把一个「不知道」伪装成「成功」——这正是 REQ-162/163 要防的。
