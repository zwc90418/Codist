DRW-0048/T03 run4 已完成，C-05 转绿，重派套件 **9/9**。`ledger_core` 仅在写入时、且唯一问题是 `block_code_table` 的版本与任务码组合违规时，透出 `E_FIELD_OUT_OF_RANGE`。普通形状错误、混合错误和账本篡改仍报 `E_SEGMENT_TAMPERED`；拒绝用例均未新增事件。

- Worker 入口 **27/27**、预检 **28/28**、通道 **11/11**、账本回归 **132/132**（含 core **17/17**、payload 形状 **18/18**）。
- 图纸 `check --stage list` 退出 0，仅保留既有 wiring 警告。重派清单已同步到 rev10，指定只读 `git status` 显示八条声明路径。

证据已写入 `dispatch/DRW-0048/T03/draft.md:1`，保留 `STATUS: draft`。未暂存、未提交，未写 `report.md`。