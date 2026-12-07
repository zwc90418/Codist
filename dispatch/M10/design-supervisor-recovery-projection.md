# DRW-0061 设计：纯域恢复投影模块与生命周期状态锚点

> 操作员 2026-12-05T07:19-05:00 选择 B。本设计只拆模块与明确投影规则，不改 REQ/AC、事件类型、队列 schema 或层间边。

## 1. 目标与边界

把 `supervisor_resume.py` 中“终态身份、驻留 attempt、因果 seq、时间投影”这一簇纯域逻辑迁入新模块 `supervisor_recovery_projection.py`（domain，≤400 行），由 `supervisor_resume.py` 复用并保持公开 API 兼容。`supervisor_wake.py` 与 `supervisor_loop.py` 的 T06 字节冻结，仅纳入 DRW-0061 累计写集与复核。

新模块负责：

- `terminal_proposal_id` / `dispatch_event` / `matching_end` / `terminal_attempt` 的纯域身份与选择；
- `_authorized` / `_task_on_drawing` / `_proposal_scope` 等只读判定；
- `_causal_scope_seqs` / `terminal_causal_seqs(events, target, observed_at=None)`；
- `aware_events_up_to` 与 `commit_time(events, observed_at, target=None)`。

`supervisor_resume.py` 保留 `TerminalDecisionError`、折叠、信封验证、裁决载荷与写侧接缝；`terminal_commit_time` 保留薄包装，将新模块 `ProjectionError` 转回既有 `TerminalDecisionError`，调用方无需改错误契约。

## 2. 生命周期投影规则

问题根因：旧实现只在目标图激活时清空全部状态，既会漏掉他图旧生命周期，又会丢弃“关闭后重开、再激活”中仍决定开放状态的重开事件。

新规则把状态分成两层：

1. **激活前锚点 `anchors[d]`**：该图在激活前最后一次 `drawing.closed/reopened` 的 seq，用于解释激活时的开放/关闭基线。
2. **激活后状态 `states[d]`**：当前激活轮次内随后发生的关闭/重开 seq。

合法 `drawing.activated` 时：

- 若已有激活后状态，以最后一条作为候选基线；否则沿用旧锚点；
- `observed_at=None` 时保守保留最后候选；
- `observed_at` 已给时，只有候选中存在 `at <= observed_at` 的事件才保留锚点；全未来旧生命周期不抬高当前时钟；
- 清空激活后状态，写入新锚点。

纳入因果集合时：

- 当前激活轮次若有 `states[d]`，只纳入这些状态，丢弃旧锚点（新状态已完全取代旧基线）；
- 若没有激活后状态，才纳入锚点。

`terminal_commit_time` 必须把 `observed_at` 传给 `terminal_causal_seqs`。直接调用 `terminal_causal_seqs` 的旧代码保持兼容；新测试显式传 `observed_at`。

## 3. 必须同时成立的反例

| 反例 | 要求 |
|---|---|
| B 旧关闭(t+30)→B 重开(t)→B 再激活→B 当前关闭→A 请求 | 旧关闭/重开不得进入因果；当前关闭进入；commit 取当前关闭时间 |
| A 关闭(t−1)→A 重开(t+3)→A 激活/任务/请求(t) | 重开进入因果；commit 至少到 t+3；投影后 A 仍活动，terminal_attempt 可绑定 |
| 旧关闭与旧重开均在 t+30、随后 A 激活/请求(t) | 全未来旧生命周期不得进入因果；commit 保持 t |
| 当前激活后关闭/重开 | 两条都进入因果，commit 取两者最大时间 |
| 激活早于目标图的他图历史 | 仍不得进入目标因果集合 |

## 4. 仓外原型证据

督导已在仓外副本验证“锚点/激活后状态分离 + observed_at”算法：

- C-24 observed_at 正反例通过；
- 原 P2 探针不再复现（commit 延迟 0 秒）；
- T06 正式 P1 探针不再复现（commit 到 t+3，投影活动，terminal_attempt 存在）；
- 98 项聚焦通过。

证据：`dispatch/DRW-0059/T06/run/anchor-*.out`、`anchor-results.json`。原型仅验证算法，不替代 DRW-0061 独立 @2。

## 5. DRW-0061 写集与门禁

累计写集六文件：

- `src/codist/supervisor_recovery_projection.py`（新建 domain，≤400）
- `src/codist/supervisor_resume.py`（迁移并薄委托，≤400，预计净减）
- `src/codist/supervisor_wake.py`（T06 字节冻结）
- `src/codist/supervisor_loop.py`（T06 字节冻结）
- `tests/test_supervisor_recovery_projection.py`（新建）
- `tests/test_supervisor_recovery_boundaries.py`（补 observed_at 与重开反例）

门禁：新模块测试、恢复边界测试、`tests.test_supervisor_resume`、98 项聚焦、wake 三触发器、startup、ARCH rev73、DRW-0061 rev1、行数与 diff check。B25 `plan-segments` 既有失败如实记录。

## 6. 停止线

DRW-0061 正式累计 @2 若再出现新 P1，停止同模块补丁链，呈交操作员决定是否新开架构重构或调整验收时序；不得继续在 `supervisor_resume.py` 内堆特例。
