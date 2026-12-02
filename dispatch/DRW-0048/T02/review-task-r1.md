# DRW-0048/T02 只读评审（gpt-6.2-astra）

你是独立只读评审。对象：`DRW-0048` rev4 / T02（REQ-186 / AC-212，图纸终态三种 `basis`）。
**不跑测试套件、不改任何文件、不写 Git**；只读代码、账本与证据，输出 P0/P1/P2/P3 计数与逐条 finding。

## 事实

- 图纸：`drawings/DRW-0048.md` rev4，T02 机器块（`task_id: T02`，`L765` 起）；`C-01..C-08` 见 `tasks[T02].steps`。
- 候选实现：`src/codist/drawing.py`（`close_drawing` 增 `basis` 谓词）、`src/codist/closure.py`（三类核数）、`tests/test_m10_close_basis.py`（7 例）、`dispatch/M9/historical-close/manifest.json`（21 图）。
- 督导实测：`tests.test_m10_close_basis` **7/7 OK**（含 `test_historical_manifest_closes_exactly_twenty_one`）；`ledger verify --full` 退出 0。
- 真实销账刚由获授权督导执行（操作员 2026-11-30T08:09+08:00 授权，见 `dispatch/M10/operator-authorizations.md`）：
  - `grant.recorded` seq **1335**：`scope.kind=historical_close@1`、`drawing_ids` = 21 图、`reason` 含 `manifest_path` + `manifest_sha256=05004e42…`、`expires_at=2026-12-31T23:59:59+08:00`、`capability_ref=operator@2026-11-30T08:09+08:00:m10a-historical-close`。
  - `drawing.closed` seq **1336–1356**：21 条，全部 `basis.kind=historical_pre_ledger`、`basis.grant_seq=1335`。
- 未完成的已知项：`arch check` 因 R1 棘轮超限仍失败（`drawing.py` 1519→1650、`closure.py` 1438→1476、`ledger_shapes.py` 443→517、`worker.py` 超 400 且不在基线）；这是**另一件事**，请只核它是否被 T02 越权处理（例如改基线/审批/关闭 `arch check`）。

## 必答问题

1. **五条判据**：`_historical_close_basis` 是否逐条实现——已注册、无 `task.*`/`dispatch.*`、里程碑已收口、未重开、操作员授权绑定清单字节？清单行与账本行是否**逐字段相等**才算通过？有没有把「机器接受」当成「无破坏已签署」？
2. **只写合法事件**：21 条关图前后，这 21 个 `drawing_id` 上是否存在任何 `task.*`/`dispatch.*` 补造事件？是否只产生 `drawing.closed`？（可查 `ledger/current.jsonl` seq 1336–1356 与全账本扫描。）
3. **三类 basis 与核数**：`close_drawing` 是否只有 `accepted_task`（缺省，行为不变）/`superseded_chain`/`historical_pre_ledger` 三类？`closure.py` 是否只有 `accepted_task` 计入 `verified`、另两类计入 `closed_with_waiver`，且不重复计数？
4. **替代链**：`superseded_chain` 是否只接受「从 skipped 收口任务通向已受理继任端」，链断/成环/终点未受理是否都拒？
5. **测试诚实性**：7 例是否逐条对得上 C-01..C-08？有没有为变绿删改既有断言、把 red 改 green、或用夹具冒充真实销账？C-07 是否在真实账本上核对 21 条实际事件与报告总数？
6. **副作用**：一次关 21 图是否影响 `codist.next`、`plan`、`drawing.reopened` 路径或后续 `drawing close` 的判定？有没有留下不可恢复的独占状态？

## 输出格式

```
P0: n
P1: n
P2: n
P3: n

## 六问裁定
1. 五条判据：
2. 只写合法事件：
3. 三类 basis 与核数：
4. 替代链：
5. 测试诚实性：
6. 副作用：

## Findings
- [P?] `file:line` — 问题、证据、建议修法

## 结论
pass / fail
```

P0=不可复现/假绿；P1=真缺陷或验收不成立；P2=漂移/缺证据；P3=文字。只读，不跑套件。
