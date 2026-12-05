VERDICT: pass-with-notes  
COUNTS: P0=0 P1=0 P2=0 P3=1  
FINDINGS:

- [P3] `dispatch/M10/ARCH-0001.rev74.md:1509`，机器块 `title` | 标题沿用 rev73，仍写 PRD rev48，并把 `supervisor_recovery_projection` 标为 planned；建议改为「M10C 收敛地基：单一可见账本与任务谱系止损」。 | 同一机器块第 1513 行已固定 PRD rev53，第 3080 行已标 `existing`。结构化字段正确，标题滞后不阻断注册。

COVERAGE: 已核过已注册 rev73 快照到 rev74 候选的全部正文与机器块变更。受审正文 SHA-256 为 `32e641e4b4839c1ed48f53e3964cb3920828e062ae033f0fcb64cff54f9f43a1`，机器块 artifact hash 为 `4de7a8e0ae8f5479e04f4a2c71f1bc5402825ff2039ee96157ef3370fef365f5`，均与给定值一致。以下 ARCH 行号均指 rev74 候选。

1. **模块归属合理。** 第 3083–3092 行分别登记 `ledger_time_view` 为 `ledger/domain/planned`、`supervisor_lineage` 为 `supervisor/domain/planned`，两者均尚未落盘。前者统一计算有效时间与可见前缀，符合 PRD rev53 第 2577 行的 REQ-210；后者判定谱系累计、清零和阻塞阈值，符合第 2588 行的 REQ-211。锁内读钟、追加事件和写收件箱由现有外层执行，两个纯模块无需反向依赖。第 1872–1897 行的 `depends_on` 支持该方向，候选未引入层间环。
2. **恢复投影有落盘依据。** `src/codist/supervisor_recovery_projection.py:317` 已定义可见事件投影，`src/codist/supervisor_resume.py:13` 已导入该模块。第 3077–3080 行改为 `existing` 符合 `arch_model.py:81–83` 的文件存在性口径。候选未声明任务已验收，`codist.next` 仍报告 DRW-0063/T01 缺少 `task.completed` 和 `task.accepted`。
3. **PRD 引用闭合。** 第 1511–1514 行的 PRD rev53 与 hash 匹配 `prd.registered` seq 1890。第 1535、1863 行分别由 ledger 认领 REQ-210、supervisor 认领 REQ-211。第 3932–3940 行的 M10C `target_state` 同时列出两个模块，`req_refs` 恰为这两条需求，与 PRD 的 AC-236、AC-237 对应（PRD 第 7169–7170、7198–7199 行）。
4. **变更在授权内。** 机器块仅变更 `revision`、`prd`、`components`、`modules`、`target_state`、`confirmation`。`layers` 及层间边（第 1870 行起）、`adrs`（3168）、`technology`（3604）、`build_buy`（3661）、既有组件职责和棘轮基线标记（675）均与 rev73 相同。第 4119–4120 行更新了本次确认依据。讨论记录第 7 行明确授权的是调查草稿 §05/§06，其内容记录在该文件 §02/§03；候选未纳入第 40–47 行列出的顺延事项。
5. **本次独立评审支持注册 ARCH rev74。** 架构内容无阻断缺口，唯一备注为标题滞后。全程只读，未运行测试、未修改文件。