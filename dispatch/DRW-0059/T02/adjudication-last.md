# DRW-0059/T02 最后 P1 督导裁决

## 结论

独立调查 `dispatch/M10/investigation-t02-last-p1.md`（SHA-256 `c07a8aa8c24c14f9ba31ff6175a7e649d9dfe2d063bb795563ecf5634ef448e2`）动态确认 F-01/F-02/F-03 均为真，并定位两处同根邻近边界。督导采纳：

1. **F-01**：保持 `PreparedRun.head_hash` 为完整物理账本头；在唤醒侧新增纯函数 `resumed_ledger_head`，校验可见前缀零漂移、超前事件不改变 pin/请求/终态授权/未决信号后，才返回完整账本头。
2. **F-02**：无状态纯折叠在终态形成前缀 `seq < ended.seq` 冻结 continue 候选集；终态形成后的事后裁决不得改变候选数。明确 `repair/fix-only` 由独立信号守护，不占 continue 槽位。
3. **F-03**：`verdict` 与 `proposal_decision` 冲突即拒；单一权威值同时驱动 summary、ops_data 与账本载荷。`accept_review` 拒绝负向值。
4. **同根边界 A**：`_verify_no_drift_check` 支持时间过滤后的非连续子序列，按 seq 校验历史未分叉，并检查缺口/尾部事件无相关漂移。
5. **同根边界 B**：普通裁决与 `accept_review` 同步使用同一裁决字段权威，消除摘要/载荷倒置。

## 写集与验收

仅修改 `supervisor_resume.py`、`supervisor_wake.py`、`supervisor_authority.py`、`tests/test_supervisor_resume.py`；`supervisor.py` 本轮零改动。`supervisor_resume.py` 目标 398 行，其余生产文件 400 行，均 ≤400。禁止修改 `worker.py`、`doctor.py`、`supervisor_loop.py`、`supervisor_reconcile.py`、图纸、账本、注册表、`.codist/` 或正式评审报告。

修复后旧累计包 `0068416e…` 作废；宿主必须重建五文件累计包并正式 @2 达到 P0/P1=0 后受理。F-04/F-05 必要接线范围维持 REQ-161 口径。
