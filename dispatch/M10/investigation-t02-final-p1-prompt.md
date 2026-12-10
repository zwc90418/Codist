# T02 累计终审新 P1 定向调查：时间投影、journal 重放与声明写集裁决

你是只读调查 worker。不要修改仓库、账本、注册表、图纸、评审报告或运行状态；只把完整报告写到 `dispatch/M10/investigation-t02-final-p1.md`。中文，结论先行，附 file:line 与可复核事实；可仅在仓外临时目录动态复现。

## 背景

- T02 r5 修复后重建累计包 `b67b8813…`，官方收尾轮 `D-99c200b6c26242f39f45fb9e23d63f91` 正式 @2 结论 fail。
- P1：
  - F-01：`terminal_commit_time` 取整本账本与当前时钟最大时间，无关未来事件把批准推迟到未来，下一 tick 仍暂停。
  - F-03：首次普通裁决经 `_ordered_events` 排除无时区旧记录，但 journal 重放 `verify_journal_entry` 检查全部事件，导致已成功普通裁决同键重放报 `/journal`。
  - F-05/F-06：`supervisor.py` 与 `supervisor_authority.py` 不在图纸 T02 `writes` 中，被 baseline 评审升为 P1；但 REQ-161/AC-187 明确 declared 只用于影响面评审、不是允许写集。
- P2：F-02 wake evidence 未含终态信封路径；F-04 直接调用 `AdjudicationRecorder.plan` 且 now 早于 ended 时仍可规划批准。
- 当前五文件冻结，T02 已派工处于 frozen；不允许原地 repair_amend 改图纸。

## 必读

- `reviews/D-99c200b6c26242f39f45fb9e23d63f91.json`
- `reviews/D-8a6ee5f97f7f4579bb02f695926cd7ea.json`
- `dispatch/DRW-0059/T02/adjudication-r5.md`
- `dispatch/M10/investigation-t02-r5-p1.md`
- `src/codist/supervisor_resume.py`
- `src/codist/supervisor_authority.py`
- `src/codist/supervisor.py`
- `src/codist/supervisor_wake.py`
- `tests/test_supervisor_resume.py`
- `prd/PRD-0001.md`（REQ-161、AC-187 原文）
- `drawings/DRW-0059.md`（T02 writes 与 AC-230）

## 调查任务

1. 动态复现 F-01/F-03，判定真伪与最小修复；检查 r5 的“强制时区 + 全前缀最大时间”方案应如何收紧为“相关终态链时间 + 当前时钟”，同时保留时钟滞后正例。
2. 比较 F-03 修法：A journal 重放仅检查 `snap_seq < seq <= base_seq`；B 重放复用首次规划的同一时间过滤；C 其它。要求普通裁决与终态裁决幂等重放都不误伤。
3. 核实 F-05/F-06 是否属于评审误报：引用 REQ-161/AC-187 与 defect-log B17，给出可用 `finding.adjudicated` 的合法裁决口径；若仍须改图，说明 frozen 任务下的可行路径与是否触及操作员禁区。
4. 评估 P2 F-02/F-04 是否应在本轮一并修复或登记清债，给出成本/风险建议。
5. 检查三条代码/契约问题是否同根、是否还有第五个同类边界；给出有界结论。
6. 给出最小写集、行数预算与测试矩阵；任何修复仍在 T02 五文件内，生产文件 ≤400 行。
7. 明确修复后累计包必须再次重建并正式 @2 复审；给出 go/no-go，不得无条件放行。

## 输出格式

- `结论`
- `F-01/F-03 事实链与动态复现`
- `F-05/F-06 裁决口径`
- `P2 处置建议`
- `最小修复设计`
- `测试矩阵与写集`
- `go/no-go 与残余风险`
