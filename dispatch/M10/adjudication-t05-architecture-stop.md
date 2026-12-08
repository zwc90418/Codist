# DRW-0059/T05 r4 硬止损：架构/图纸层裁定

> 角色：督导本人只读调查与裁决。调查 worker 额度已耗尽，未再派调查 worker。未修改生产代码、测试、账本、注册表或正式评审报告；动态复现使用仓内临时目录中的离线夹具，不触碰真实账本。

## 结论

正式累计报告 `reviews/D-76c6a1f6eabe43e49b4be6749a6720ee.json`（SHA-256 `998b03951abba592a37278d7eb74926ec35b215457a2b1d8e3cf2fc544b85767`）的 F-01/F-02 均为真，严重度维持 **P1**。r4 硬止损触发：**停止 T05 同五文件补丁链，不受理 T05，不派 T03**。

两条 P1 不是同一局部代码质量问题，而是跨“提交时点投影”和“冷启动在途元数据归属”的契约边界：

| 发现 | 动态事实 | 根因 | 裁定 |
|---|---|---|---|
| F-01 未来 `note.closed` 隐藏当前风险 | tick `t` 的风险与 `t+3s` 关闭均在锁内物理账本中时，`_task_event` 未拒绝，实际写入 `task.completed` | `_verify_no_drift_check` 用完整物理账本构造关闭集合，却没有接收/应用提交时刻 `stamp` | P1；新建 T06，明确“物理头用于并发防漂移，风险关闭只按提交 tick 的可见时点计算” |
| F-02 自定义收件箱冷启动丢失 | 持久化 `InflightMeta.inbox_dir` 可直接找到信封；按 `run_id` 重建后找不到；真实 `cold_tick` 返回 `in_flight`，零 `dispatch.ended` | `_reconcile_startup` 用账本 `run_id` 覆盖元数据时丢弃 `inbox_dir`；`_consume` 也只按默认 `run/inbox` 查找 | P1；新建 T06，明确“持久化在途元数据是收件箱目录的唯一权威，账本只补 run_id/pid，不覆盖 inbox_dir” |

动态证据：`dispatch/DRW-0059/T05/run/r4-final-p1-probe.json`。两项均 `p1_reproduced=true`。

## 图纸层决定

1. 使用 DRW-0059 最后一次可用 repair amend（有效预算 3、已用 2）生成 **rev4**，只新增 repair 任务 **T06**；T01–T05 机器块逐字保持不变。
2. T06 完整声明四个写集文件：`supervisor_wake.py`、`supervisor_loop.py`、`supervisor_resume.py`、新建 `tests/test_supervisor_recovery_boundaries.py`。既有 2004 行恢复测试文件不再继续膨胀；`supervisor.py`、`supervisor_authority.py` 冻结；不改 review/worker/closure/drawing 模块。
3. T06 同时修复已登记的 `T05-R4-P2-CAUSAL-CLOCK`：因果状态只取目标图当前激活生命周期，旧激活轮的关闭/重开不得抬高当前裁决时间。该 P2 与本轮时间投影同根，一并收口比留到 M10C 再改同一文件更安全。
4. T05 在 T06 注册后以 `task.skipped(kind=superseded, superseded_by=T06)` 退出；不得把带 P1 的 T05 报告伪装成验收。T02 暂不受理。
5. T06 通过独立 @2（P0/P1=0）、督导复跑并受理后，按最终字节重建 T02 五文件累计包并做正式 @2；T02 的五文件范围不变，T06 已受理报告作为 `supervisor_loop.py` 外部接线证据。之后才进入 T03。
6. 若 T06 正式 @2 再出现新 P1，不再追加同图 repair；停止 M10B 施工，呈交操作员决定新图/ARCH 重构方案。

## 必须新增的正反回归

- 未来关闭不得解除当前风险；同 tick 可见关闭可以解除；阻断时零任务事件。
- 自定义收件箱在无预写 `dispatch.ended` 的冷启动下生成绑定自定义路径的 ended；缺失/错身份元数据 fail-closed。
- 同图多轮激活时，旧关闭带较晚时间戳不得延迟批准；当前生命周期关闭仍须进入因果时间；激活早于目标的他图仍排除。
- 既有 C-18..C-21、98 项聚焦、wake 三触发器、ARCH、rev4 图纸、行数与 diff check 全绿；B25 `plan-segments` 既有失败如实记录。

## 授权与边界

本轮只新增 repair 任务、补登记必要写集与回归，不新增/删改 REQ/AC，不改 ARCH 层间边或技术，不调整 REQ-39 预算，不豁免 P2。使用现有无人值守承继授权：

`operator@2026-12-04T14:52:24-05:00:m10b-unattended-succession#DRW-0059/rev4-T06`

四禁区不扩权。T06 注册前保持 T05 暂停，不启动任何 worker。
