# DRW-0059/T05 r2 督导裁决

## 结论

独立调查 `dispatch/M10/investigation-t05-r2.md`（SHA-256 `5908796bdc96ca5552508d0c709c8bd1138e7ae6cc8e1f460f734f2f6c0ec987`）在仓外复现并确认正式报告 `reviews/D-1d295ab81523402488a79b15c9ba795c.json` 的 F-01/F-02/F-03 均真实，严重度维持 P1/P2/P2。督导采纳其最小修复方向，并增加拒绝语义约束：

1. **F-01（P1）**：常驻完成路径只对风险/提案信号使用本 tick 的 `aware_events_up_to(events, at)` 可见视图；`_advance` 仍使用完整物理账本，保持既有物理头并发保护。未来 `note.closed` 或 `proposal.decided` 不得提前消除当前风险/未决信号。
2. **F-02（P2）**：`terminal_commit_time` 的本轮提案集合同时受 `requested.seq < proposal.raised.seq <= ended.seq` 约束；本轮请求之前已结清的旧提案及其裁决不得抬高本轮批准时间。`proposal.decided` 按同一 proposal_id 的真实因果归属处理，不机械新增下界。
3. **F-03（P2）**：pending 恢复出现更新的终态因果事实时，必须在同一锁内重新规划并改写 pending 后提交，实际事件 at、ops at 与 snapshot 必须反映新事实。无新因果事实时保留原 planned at 恢复。**硬约束**：重规划后若授权/收敛判定拒绝，必须保持原 pending 不变、零 dispatch/零裁决追加，并返回既有冲突/拒绝语义；不得因简单 fallthrough 产生半提交或错误 capability.denied。
4. 调查未发现必须同轮修复的第四处缺陷，不做预防性扩范围。常驻 `_advance` 仍读物理账本属 HEAD 既有边界，登记 `T05-R2-P3-ADVANCE-PHYSICAL-VIEW`，owner=supervisor、due=M10C 开工前；本轮不改。

## 写集与门禁

仅允许修改 `src/codist/supervisor_resume.py`、`src/codist/supervisor_wake.py`、`src/codist/supervisor.py`、`tests/test_supervisor_resume.py`；`src/codist/supervisor_authority.py` 保持冻结字节。前三文件各 ≤400 行且相对当前净增 0；不得改 `supervisor_judge.py`、`worker.py`、`supervisor_loop.py` 等禁写模块。

必须新增 3 个反例与 2 个正例：未来风险关闭不得放行/可见关闭可放行、旧已决提案不得延迟本轮批准、新因果事实触发 pending 重规划且同键重放返回同一事件/无新因果事实保留 planned at。补测重规划拒绝时 pending 不变且零追加。

运行 C-18/C-19/C-20/C-21、聚焦 82 项及新增回归、wake 三触发器、当前 ARCH、rev3 图纸、行数与 diff check。轮内自审只作诊断；本轮交回 `propose_pending`，宿主重建五文件累计包后必须重新正式 @2，P0/P1=0 方可受理。
