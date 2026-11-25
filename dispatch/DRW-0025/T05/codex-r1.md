**T05 仍阻塞，已提交 `PROPOSE: repair`。** 未改生产代码或仓库账本，未伪造派发事实，也未标记 `STATUS: done`。详见 `dispatch/DRW-0025/T05/blocked.md:15`。

- **AC-200/c1：** 实际 worker 发布端仍把 `report_path` 写死为 `null`，且不在 R1 写集内。离线探针确认：冷启动解析器拒绝 `notes`，账本拒绝三种 `dispatch.*` 事件的顶层 `run_id`。这不是事件写序问题。
- **验证：** `run/01..08` 已落盘。六条图纸命令均因测试模块缺失而退出，C-01 不算有效红测；定向套件另有两条配置写入失败。`arch check` 退出 0。c4 的回收与切组尚未施工。

**请裁定下一步：** 扩权 `worker.py`、`worker_notifier.py`、`supervisor_reconcile.py` 及对应合同测试，并明确 `requested` / `started` 中 `run_id` 的合法存放位置。无需放宽 `ledger_core.py` 的前置校验。