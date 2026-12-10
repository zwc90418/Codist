# DRW-0064/T01 新 P1 独立调查后裁决

## 结论

独立只读调查确认官方 HostReview 的两条 P1 与两条 P2 均为真实缺陷，并发现 F-02 同源波及 `drawing register`。共同根因是 REQ-210 的“锁内门时 + 连续可见前缀”不变式尚未覆盖暖交接与门禁裁决折叠；现有 23×4 矩阵、隐藏事实反例与 AST 门漏覆这两个真实入口。

督导采纳调查推荐的**方案 A（现有模块内补唯一不变式/单一入口）**作为后续修复设计，但**不直接派工**：操作员明确授权的“一轮 T01 修复”已消耗，当前需要操作员决定是否再授予一轮有界修复。T01 继续不受理，不提交/push、不更新 PR #6、不派 T02。

## 调查与证据

- 调查派工：`D-adhoc-6fc293755c1147d3`；运行：`754bdbdd7a854475983dfae50a367d74`；seq 2112–2114，`outcome=returned`。
- 调查报告：`dispatch/M10/investigation-t01-hostreview-r1.md`；原始答复 SHA-256 `7aa484a6d6a885b235c6d554cc0500b7e0c498ec0d856a548189d380394d1b41`。
- 调查为静态文件阅读，未运行命令、测试、扫描或 Git；督导已对照官方报告与关键代码路径复核，不把静态调查写成动态复现。
- 官方报告：`reviews/D-f3a7d6876e5244aa81c54a84a98ee303.json`，P0=0 / P1=2 / P2=2 / P3=0。

## 方案 A 的授权边界

拟修复范围（全部在 T01 已声明 53 路径写集内）：

1. `supervisor_handover.py` + `supervisor.py`：暖交接/接管在账本锁内重取 `gate_view` 并重验未结事项，租约轮换与 `supervisor.handover` 追加置于同一锁序；`--check` 保持只读。
2. `gate_adjudication.py`：`decide`、`fold_findings`、`verify_drawing_close` 统一核验裁决事件自身位于连续可见前缀，并补有效时刻授权窗口校验。
3. `ledger_time_view.py` + `closure_debt.py` + `closure.py`：补本地日期连续前缀助手，消除 `.date()` 逐行筛选造成的不连续事件集。
4. `supervisor_loop.py`：冷启动先排除已有物理终态轮次，再决定是否采集补丁。
5. `tests/test_ledger_time_view.py`：补 F-01–F-04 正反例、`supervisor.handover` 两个矩阵入口、隐藏 `finding.adjudicated@2` 反例与 `.date()` AST 传播；保留全部既有 C-02–C-08、旧六项回归和 23×4 矩阵。

硬约束：

- 不缩 REQ-210 / AC-236，不豁免 P2，不删测试、skip/expectedFailure、force 后门或放宽门禁。
- 不改历史账本、PRD、ARCH、图纸机器块、注册表或正式评审报告。
- `supervisor.py` ≤400、`closure_debt.py` ≤428、`supervisor_loop.py` ≤400、`closure.py` ≤1500，单函数 ≤150；不得分号压缩或删注释凑行数。
- 若必须新增模块、升版 DRW-0064、越出 53 路径，或 AST 扩追后暴露写集外生产违规，立即停工转方案 B，不自行扩权。
- 修复后仍须重建累计包、冻结工作树、派零改动官方 HostReview；若再出现 P0/P1 或旧六项复发，立即停止，不盲开下一轮。

## 待操作员决定

- **A（推荐）**：再授权一轮有界修复，范围严格为上述 F-01–F-04 与矩阵/AST 补证；完成后走官方 HostReview，P0/P1=0 且旧六项不复发才进入验收。
- **B**：不再修复，保持 T01 未受理，升版/拆分 DRW-0064 或暂停该任务，保留现有 WIP 与全部证据。

在操作员选择前，督导只做文档与证据收尾，不修改生产代码或测试。
