# DRW-0043/T01 施工要点（评审/债务/透镜 8 条 P2）

## 本班职责

修 8 条 P2，全部在「评审入口 → 债表读写 → 争议/豁免合并 → 透镜作答核对」这条链上：
`D-24d8b225` F-05/F-06、`D-ceeceaf8` F-32-01/02/03、`D-c8f3d106` F-01、`D-5c37a92c` F-01/F-02。
原始发现文本在下面只读引用的评审记录里，逐条读；每条都有 reproduction，照它写红用例。

## 具体要做的事

1. **F-05 单一持锁**：`src/codist/review.py` 的 argue 分支现在自己取账本锁，再把 `ledger_locked=True`
   传给服务让它跳过取锁。删掉 CLI 这一层：事务起点只由服务决定，CLI 与 API 走同一条持锁操作。
2. **F-06 投影复检**：只读投影在最后一次文件采样之后才读账本。改成读完账本、算出投影之后，再复核 WAL
   与主表；任一变化就重试。不得把回滚重试后的事件套到旧债表上。
3. **F-32-01 终态取高**：同一 ID 的 `closed` 先落盘时，合并不能丢掉随后提交的合法 `waived`；两个终态按图纸
   `closed < waived` 取高，并保留 waived 的授权串与到期时间。结果不能取决于谁先写。
4. **F-32-02 错误码传播**：16 次快照不稳定后 `_read_p2` 给的是 `E_LEDGER_BUSY`；写入口现在把它吞掉，
   对 `None` 做形状校验改报 `E_REVIEW_DEBT_SHAPE`。改成原样传播原始读取错误，调用方能据错误码决定重试。
5. **F-32-03 单次读取**：债表稳定且没有恢复记录时，一次 L2/L4 快照现在会完整读取并解析债表两次。改成
   只读一次；只有确实存在 pending 恢复记录时才二次读取。回归用例要用真实读取函数统计读取次数，
   不许替换整个读取入口。
6. **D-c8f3d106 F-01 别名回归**：大小写别名用例现在区分不了「正确 casefold 回退」与「完全没有回退」。
   参数化成两组：报告 `Fix-01` 对事件 `FIX-01` 的唯一别名必须暂停；报告 `Fix-01` 与 `fix-01` 两项都暂停，
   且只提交歧义拼写的裁决后仍不推进。移除 casefold 回退后这组用例必须变红。
7. **D-5c37a92c F-01 delta 键存在性**：delta 复核现在用 `get(key)`，缺 `rule` 与显式 `rule:null` 视为相同。
   改成同时比较「键是否存在」与「值是否相等」；旧 finding 不得增删受保护的七字段。
8. **D-5c37a92c F-02 提示词回归**：现有断言在完整提示词上匹配字段名，输入快照里也含这些字段名，锁不住指令。
   改成在输入快照之外单独断言 delta 指令列出的七字段。
9. **先红后绿**：为 1–8 各写能复现现状的用例，先跑出失败并落红证（首次改实现之前采集，mtime 早于实现文件），
   再改实现转绿；最后跑完全部回归跑道。
10. **评审**：按 worker 提示里的 `review run` 命令跑本轮评审（本轮 dispatch id、self-review-round 1），
    `codist.review check` 要 `records=ok`；P0、P1、P2 全清后才写 `report.md`。

## 硬约束

- `review_lenses.py` 现在 398 行：先腾再增，不许为腾行删判据。
- 只改本任务声明的文件；`supervisor_wake.py`（保护路径）、`supervisor_preview.py`（T02 写集）、
  `ledger_store.py` 一行不动。
- 不放宽 P0/P1 门禁；可重试错误不许洗成成功；同 ID 终态只许取高、不许把 waived 降回 closed。
- 回归跑道文件（`test_p2_debt_concurrency.py`、`test_ledger_query.py`、`test_m6_review.py`、
  `test_supervisor_wake.py`）一行不改。
- 红证必须原样保留，不许覆盖上一轮的产物；不执行任何 Git 写操作；不改账本、图纸与队列。
- 同一份发现最多两轮；仍过不去就停下并在报告里写清卡在哪条判据，不要自行豁免或改判。

## 只读引用

- src/codist/review.py
- src/codist/review_debt.py
- src/codist/review_lenses.py
- tests/test_review_debt_dispute_atomic.py
- tests/test_p2_debt_single_read.py
- tests/test_p2_debt_gate.py
- tests/test_review_lenses.py
- reviews/D-24d8b22554354feb940cf70e3720d4f6-r2.json
- reviews/D-ceeceaf88bb5441ab4a155183bce215a.json
- reviews/D-c8f3d1067bc7422bb700642fd66487e1.json
- reviews/D-5c37a92c782c45a59156fc9f9cdc1874.json
