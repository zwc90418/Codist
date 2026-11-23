# T05 督导裁定（第 2 轮）：自审上限与当前轮次的权威来源（2026-11-23T16:25+08:00）

## 直接回答你的两个问题

1. **自审上限取 REQ-167 的有效配置**（`agents_config.resolve` 的 `max_self_review_rounds`，默认 3）。
   它是配置权威，**不进账本**——别去账本里找它。
2. **当前自审轮次 = 该 `task_id` 在账本里的自审轮次计数**，口径写死为：
   `rounds = |{e : e.type == "review.requested" and e.payload.task_id == task_id}|`
   —— 只有**已落账的评审请求**才算一轮；`dispatch.ended` 是派发次数，**不等于**自审轮次，不要混用。

## 旧记录缺值口径（不猜）

- 没有 `task_id` 的 `review.requested` 一律进 `ambiguous_history[]`（带 seq 与原因），**不计数**。
- 一个任务若既有记录无法归属，L1 输出 `self_review: {"limit": N, "rounds": null, "ambiguous": k}`，
  `rounds` 为 **null 而不是 0**——「不知道」和「零轮」必须可区分。这是硬要求。

## 为什么

上限是配置（谁配谁负责），轮次是发生过的事实（账本负责），两者不同权威，不能互相替代；
`rounds: 0` 会让督导误判「还没审过」，而 `null` 会逼调用方显式处理未知。

## 仍然不变

C-01 红 → C-02..C-04 绿；`--help` 与真实 tier 两层证据；L1 字节实测（587/515/518）保留；
允许改的范围仍是 `ledger_shapes.py`（补 `task_id`）与 `dispatch.py`（只读辅助）。
