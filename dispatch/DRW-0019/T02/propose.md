# DRW-0019 / T02：`propose(repair)`——登记 `review.failed` 为账本事件

**决定：`propose(repair)`。不阻塞本任务交付**：通道判定与全失败不放行已按
`review_channel` 的权限交付；本申请只针对“事件登记”这一件越权事。

## 卡在哪条规则

- REQ-19 / AC-27/c3 要求：全失败落 `review.failed`、不放行。
- `docs/M6-REVIEW-REQUIREMENTS.md` §4.3 把
  `review.failed{review_id, reason, attempts[], retry_after?, at}` 写成**账本事件**。
- 但 `src/codist/ledger_core.EVENT_TYPES` 与 `src/codist/ledger_shapes.SHAPES`
  没有 `review.failed`；`Ledger.append` 对未登记事件直接抛
  `CapabilityError("未登记的事件类型")`，`ledger_shapes` 也没有它的 payload 形状。
- T02 的写集合只有 `src/codist/review_channel.py`、`tests/test_review_channel.py`、
  `tests/review_channel/`、`tests/fixtures/review-channel/`、
  `dispatch/DRW-0019/T02/`；`ledger_core.py` / `ledger_shapes.py` 不在其中，且图纸
  `must_not` 禁止本任务改账本/图纸。worker 不自裁新增事件类型。

## 本任务已做的处置（不冒充事件）

`review_channel.probe` 在全部探针失败时写
`<root>/reviews/<stem>.<key>.a<attempt>.review.failed.json`（`key` 是
`(config_sha256, artifact, artifact_sha256)` 的稳定摘要；每轮一份、`O_EXCL` 创建）：

```json
{"schema": "codist/review.failed@1", "type": "review.failed",
 "review_id": "...", "artifact": "...", "artifact_sha256": "...",
 "config_sha256": "...", "reason": "no_channel", "attempts": [...],
 "retry_after": [900, 3600, 10800], "attempt": 1,
 "at": "<注入时钟>", "released": false}
```

并把 `ok` 置 false → `codist.review run` 退 2、不写报告；`backoff` 校验
`released is false`、缺 `retry_after` 一段即 `E_FIELD_MISSING`（W-05）。这是
“落事实 + 不放行”，但**不是**账本事件。

## 请谁修、修什么

- 归属：`ledger_core` / `ledger_shapes` 的 owner（DRW-0016/T07 或 M7 的账本侧）。
- 动作：把 `review.failed` 加进 `EVENT_TYPES`、`_CAPABILITIES`（reviewer 或
  reviewer 角色）与 `SHAPES`（`review_id` / `reason` / `attempts` / `at` 必填，
  `retry_after` 可选但恰好三段），并在 `review_channel` 获得写权限后由
  `backoff`/`probe` 侧落事件；M6 期间可保留 reviews 侧记录作为可读投影。
- 影响：不加事件也能过 AC-27/c3 的测试（记录 + ok=false），但“落 review.failed”
  在账本语义上仍是一条待修的根事实，不能当成已完成。

## 第二项 `propose(repair)`：T07 `tick` 的“查—写”原子去重

`review_channel.backoff` 提供了可幂等的派发标识
`dispatch_review_id(record) = <review_id>.a<attempt>`（每轮一条），但**查与写不在
同一把锁里**：

1. `backoff` 读账本判断 `<review_id>.a<attempt>` 是否已派发；
2. `review.py:command_tick` 之后才 `Ledger.append("review.requested", ...)`。

两个并发 `tick` 可以都读到“未派发”，随后各追加一条 `review.requested`。T02 无权改
`review.py`，也无法在 `backoff` 返回后继续持锁（Windows 无 dir_fd，持锁返回会与
`Ledger.locked()` 冲突）。请在 T07 侧把去重与追加放进**同一个账本锁**：

- 在 `command_tick` 的 `ledger.locked()` 内按 `(event, payload.review_id)` 查重；
- 已存在则跳过并计入 `skipped`，不追加第二条；
- `review_channel.backoff` 继续只读地给出 `due`（含 attempt 级 id），不越权写账本。

本任务已交付的语义：串行重复 tick 不再追加（`Backoff.test_c1` 有一条断言）；
并发面是 T07 的 repair，不是 T02 能单独关闭的。
