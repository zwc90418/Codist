# DRW-0059/T02 累计终审最终裁决

## 结论

独立调查 `dispatch/M10/investigation-t02-final-p1.md`（SHA-256 `19cf6584793097f0ecc258741db9d96693772d1f25bbedabbe27e9b3ee0145a5`）确认 F-01/F-03/F-02/F-04 均为真，并给出五文件内闭合原型。督导采纳：

1. **F-01**：`terminal_commit_time` 保留全量时区硬检，但只对目标任务终态因果链与 `observed_at` 取上界；无关未来事件不得推迟批准。
2. **F-03**：journal 重放复用首次规划的 `_ordered_events(..., now=rec_at)` 核对 `snap_seq`，仅 `terminal_resume` 对无时区事件硬拒；普通裁决首次与重放必须同口径。
3. **F-02**：唤醒包透传终态信封路径，连续多 tick 先完成 `_poll` 对账再发暂停包，确保可直接按 wake 字段裁决。
4. **F-04**：直接 `AdjudicationRecorder.plan` 的终态路径先校验相关终态链时间不晚于 `moment`，并统一消费 `ordered` 事件视图。
5. **静态回归**：`supervisor.py` 改用 `ledger_store.CURRENT_SEGMENT`，消除 `test_plan_segments` 字面量白名单回归。

## F-05/F-06 范围口径

REQ-161、AC-187/c1、AC-170/c5 与 defect-log B17 明确：`declared` 仅用于影响面评审，不是允许写集。`supervisor.py` 与 `supervisor_authority.py` 是 T02 持租约裁决与恢复入口的必要接线，不构成越权。后续 task_guidance 必须保留该五文件接线说明；新累计 @2 报告若在零行为缺陷下仍纯因声明差异判 P1，不改代码求绿，而是启用调查核实的 rev3 新增 repair 任务 T05 兜底路径。

## 写集与验收

仅允许 T02 五文件：`supervisor_resume.py`、`supervisor_wake.py`、`supervisor_authority.py`、`supervisor.py`、`tests/test_supervisor_resume.py`。四个生产文件均 ≤400 行，其余三个净增 0。禁止修改 `doctor.py`、`worker.py`、`supervisor_loop.py`、`supervisor_adhoc.py`、图纸、账本、注册表、`.codist/` 或正式评审报告。

修复后旧累计包 `b67b8813…` 作废；宿主必须相对 HEAD 重建五文件累计 diff/bundle，正式 @2 达到 P0/P1=0 后方可受理。`T02-R5-P2-JOURNAL-REPLAY` 随 F-03 修复销账；其余已登记 P2 维持 M10C 前清债。
