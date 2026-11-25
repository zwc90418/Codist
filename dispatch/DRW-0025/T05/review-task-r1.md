# 独立只读评审：DRW-0025 / T05（supervisor_wake）

你是独立评审者，**只读**：不改文件、不跑测试、不写账本。中文。

## 受审对象（T05 及其为满足 AC-200 而补齐的生产者接缝）

- `src/codist/supervisor_wake.py`（新建，service，≤400 行）
- `src/codist/supervisor_loop.py`、`src/codist/supervisor.py`（接线：tick 内单动作链、wait/logs）
- `src/codist/dispatch.py`（写 `dispatch.requested/started/ended`，`run_id` 只在 `runner` 字典内）
- `src/codist/worker.py`、`src/codist/worker_notifier.py`（终态信封：`dispatch_id` + `run_id` + `report_path`）
- `src/codist/worker_receipt.py`、`src/codist/process_tree.py`（运行时静默回收接口）
- `src/codist/supervisor_reconcile.py`（按 `dispatch_id` 关联）
- `tests/test_supervisor_wake.py`

## 判据（硬要求）

每条 finding 必须引用 `drawings/DRW-0025.md` 的 T05 `steps[].expect` / `expected[]` / `must_not[]`，
或 `prd/PRD-0001.md` 的 `AC-200` 子条款（c1–c6）/ `REQ-174` 原文片段。
引用不上的标 `"scope": "advisory"`，**不得进入 verdict 的 P0/P1**。

## 必查

1. **c1 免督导自动推进**：`.done.json` 到达后按 `completed → reviewing → accepted` 推进；
   轮内复用同轮 `@2` 报告，**不新增评审通道调用**、**0 次督导 Agent 调用**；
   报告字节变了必须 fail-closed（`test_report_changed_after_reviewing_fails_closed`）。
2. **事件绑定**：`dispatch.requested/started/ended` 的字段是否合法（`ledger_shapes` 必填集），
   `run_id` 是否只在 `runner` dict 内；`ended` 是否绑定了 receipt / review / task。
3. **c2/c3 分流与双栈**：argue/propose/max_rounds/软预算/返工/风险 note/stage=close 是否都落 `wake_packet.json`；
   Push 仅 DSH，失败退回 Pull 且留 ops；非 DSH 不尝试 Push。
4. **c4 假死自愈**：`process_tree` 运行期静默判定 + 回收 + 切组；「299s 不回收 / 300s 回收」两态是否真由注入时钟驱动；
   DSH 远端未确认终止时是否暂停而非并发重派。
5. **c6 单动作链**：一个 tick 只推进首个合法动作；验收与派工分 tick。
6. **不得**为了绿灯放宽门禁、改 `ledger_core` 校验强度、或删除既有断言。

## 输出

分级正文 + 末尾单独一段：

```json
{"verdict": "pass|pass-with-notes|fail", "p0": 0, "p1": 0, "p2": 0, "p3": 0}
```
