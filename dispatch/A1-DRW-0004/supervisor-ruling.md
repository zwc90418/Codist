# 督导裁决（补充合同 A①-7 / DRW-0004 rev6）

评审 r5 的三条已进入**生产代码**层面（`ownership.has_ledger` 的 fail-open、`_global_owner_drift` 吞错、
`scope_drift.py` 未纳入交付物）。下面是裁决，覆盖原合同的写入白名单第 1 条。

## 1. 允许改的生产文件（仅这两个）

- `src/codist/ownership.py`
- `src/codist/scope_drift.py`

条件（缺一不可，报告里逐条给证据）：

1. **现有测试全绿**：`py -m unittest discover -s tests -t .` 退出 0；计数只许增不许减。
2. **不许弱化任何断言**、不许删 case、不许改测试的期望值来迁就实现。
3. 改动只做「把 fail-open 改成 fail-closed」与「让冲突成为阻断 finding」这两件事，
   **不改事件闭集、不改 ledger 语义、不新增码**（要用既有的 `E_*`；确实需要新码 → 停下写 `blocked.md`）。
4. 每条改动都在 `drawings/DRW-0004.md` 的对应任务 `deliverables` 里声明（`name` = 文件路径，
   `shape` 写清改什么，`req_refs` 回指真实 REQ），并加一条**经公开入口**的真实断言
   （`scope_drift.check` / `ownership.owner_of`），不许只在探针自造的 `judge()` 里判定。
5. `dispatch/DRW-0004/dry-run.md` 里补这轮新增命令的输出。

## 2. F-13 的形状

`scope_drift.py` 既然被图纸声明为改动对象，就必须进交付物并带 REQ 回指；同时重跑生成脚本，
保证「图纸声称的文件集合」与「实际改动集合」一致。

## 3. 若某条改不动

不许用「探针内实现」冒充生产判定。写进 `dispatch/A1-DRW-0004/blocked.md`：哪条 finding、
卡在哪个函数、为什么不能在本轮改、你建议的最小修法。督导会在验收时决定是降级为已登记债务
还是另派一轮。

## 4. 仍然禁止

- 其它任何 `src/`、`tests/` 之外的生产改动；`prd/`、`arch/`、`ledger/`、`reviews/P2-DEBT.json`、
  其它图纸、`docs/PROGRESS.md` 一律不碰。
- 注册、Git、`--stage full` 在真仓库。
- 评审记录落盘后再改 `drawings/DRW-0004.md` 或 `dispatch/DRW-0004/dry-run.md`。
