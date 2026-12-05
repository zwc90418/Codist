root agent idle; waiting up to 2h0m0s for 1 background task(s)
已完成 R2 全部三项改动（`channel_adapter.py`/`process_tree.py` 受督导无截止模式、`worker_receipt.py` 承接红步骤核验 + `supervisor_wake.py` 切 `timeout_s=None` 与本地停滞清包、`tests/test_supervisor_wake.py` 仅修改两处 `Stall` 断言及 `tests/test_supervisor_budget.py` 补两条正负例），正在后台运行 `t06-r6` 全部门禁并追加 `gates.log`，等待执行完成通知后进入 `codex-r5` 只读复审。
`t06-r6` 全部 9 项门禁均已通过（57 项定向测试全绿、`arch check` 退出 0、全部 6 个模块 ≤400 行，`tests/test_supervisor_wake.py` 仅修改 R2 2a 授权的两处 `Stall` 断言），现正在后台执行只读独立复审 `codex-r5.md`，等待评审落盘后按结果收口 `report.md`。
## 结论

**DRW-0025/T06 已按裁定 R2 完成收口**：独立只读复审 [codex-r5.md](file:///F:/codist/dispatch/DRW-0025/T06/codex-r5.md) 结论为 **`PASS`（`P0=0, P1=0, P2=1 advisory, P3=0`）**，`t06-r6` 全部 9 项门禁（含 57 项定向测试与 `codist.arch check`）均 `exit=0`，最终施工报告已一次性落盘至 [report.md](file:///F:/codist/dispatch/DRW-0025/T06/report.md)（`STATUS: done`）。

> 本次把常驻消费接线落进 `supervisor_wake`（供督导在图纸 rev2 更正 T06 的 `not_consumed`）。

## R2 三项改动与行数核验

| 文件 | 行数（上限 400） | 变更摘要 |
|---|---:|---|
| [channel_adapter.py](file:///F:/codist/src/codist/channel_adapter.py) | 283 | 新增受督导模式（显式 `control` 或 `control.runner` 且 `timeout_s=None` 时透传 `None`）；无 `control` 默认路径保持正整数校验（`None` 报 `E_FIELD_OUT_OF_RANGE`）；`agy` 省略 `--print-timeout`（[channel_adapter.py](file:///F:/codist/src/codist/channel_adapter.py#L77-L79)、[#L165-L183](file:///F:/codist/src/codist/channel_adapter.py#L165-L183)） |
| [process_tree.py](file:///F:/codist/src/codist/process_tree.py) | 246 | 无 `control` 拒收 `timeout=None`（`E_FIELD_OUT_OF_RANGE`）；有 `control` 且 `timeout=None` 时 Windows `_wait` 与 Linux `_LINUX_OWNER` 跳过独立 deadline，仅在进程退出或 `control.cancel()` 时回收进程树（[process_tree.py](file:///F:/codist/src/codist/process_tree.py#L59-L75)、[#L170-L177](file:///F:/codist/src/codist/process_tree.py#L170-L177)、[#L197-L202](file:///F:/codist/src/codist/process_tree.py#L197-L202)） |
| [worker_receipt.py](file:///F:/codist/src/codist/worker_receipt.py) | 397 | 承接红步骤核验助手（[worker_receipt.py](file:///F:/codist/src/codist/worker_receipt.py#L345-L397)），纯 `read` 回调注入，保持 `domain` 层零跨层依赖 |
| [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py) | 351 | 保留红步骤核验同名别名（[#L12](file:///F:/codist/src/codist/supervisor_wake.py#L12)）；`start_dispatch` 删去假无限值改传 `None`（[#L342](file:///F:/codist/src/codist/supervisor_wake.py#L342)）；本地停滞回收改传 `clear_wake=True` 按本轮身份清理失效 `soft_budget` 包（[#L240](file:///F:/codist/src/codist/supervisor_wake.py#L240)） |
| [supervisor_budget.py](file:///F:/codist/src/codist/supervisor_budget.py) / [supervisor.py](file:///F:/codist/src/codist/supervisor.py) | 396 / 395 | 未改动（R4 状态保留，不新建模块、未动 `arch/**`） |
| [test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py) | 672 | 严格按 2a 仅修改 `Stall` 两处断言（[#L616-L618](file:///F:/codist/tests/test_supervisor_wake.py#L616-L618)、[#L654-L658](file:///F:/codist/tests/test_supervisor_wake.py#L654-L658)），其余全部逐字未动（完整 diff 见 [report.md](file:///F:/codist/dispatch/DRW-0025/T06/report.md) §4） |
| [test_supervisor_budget.py](file:///F:/codist/tests/test_supervisor_budget.py) | 1599 | 更新 `start_dispatch` 传 `None` 断言并补全受督导无截止正负例与 `agy` 省略 `--print-timeout` 测试（[#L1368-L1475](file:///F:/codist/tests/test_supervisor_budget.py#L1368-L1475)） |

## 证据、评审与已知残留

- **门禁收据**：[gates.log](file:///F:/codist/dispatch/DRW-0025/T06/run/gates.log) 第 1 行（红证据 `run/01-C-01-red.out`）及第 43–51 行（`t06-r6` 全绿：57/57 定向测试通过、`arch check` 退出 0）。AC-202 c1–c4 逐条文件/行号/SHA-256 见 [report.md](file:///F:/codist/dispatch/DRW-0025/T06/report.md) §2–§3。
- **评审轨迹**：[codex-r1.md](file:///F:/codist/dispatch/DRW-0025/T06/codex-r1.md) → [codex-r2.md](file:///F:/codist/dispatch/DRW-0025/T06/codex-r2.md) → [codex-r3.md](file:///F:/codist/dispatch/DRW-0025/T06/codex-r3.md) → [codex-r4.md](file:///F:/codist/dispatch/DRW-0025/T06/codex-r4.md) → [codex-r5.md](file:///F:/codist/dispatch/DRW-0025/T06/codex-r5.md)（`PASS`，`P0=0, P1=0, P2=1 advisory, P3=0`）。
- **已知残留（均登记在 [report.md](file:///F:/codist/dispatch/DRW-0025/T06/report.md) §6，`owner=supervisor`，`due=M9b`）**：R4 四项转债（P1 #1 快速完成/重启对账幂等补账、P1 #3 重启带旧包孤儿核验、P2 #1 POSIX `.del` 恢复、P2 #2 `@1` 快照兼容）+ R5 advisory P2 note（`tests/test_supervisor_budget.py:1461` 测试失败路径 `try/finally` 取消）。
- **合规**：未触碰任何禁写路径，未写 Git，未写仓库账本，未建 DSH 子会话，未写 `run/inbox/*.done.json`。
