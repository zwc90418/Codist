R1 实现与离线验证完成。当前状态为 `blocked`，等待督导从外层会话发起独立评审。

- `arch check` 和 `arch register` 以已注册 ARCH 快照为基线锚。额度变更须有绑定父基线、目标版本和额度差异的有效授权。注册在账本锁内复核。
- 107 项定向测试通过。rev22 的 `arch check` 退出码为 `0`，四条 `W_ARCH_RATCHET_APPROVED` 逐字不变。`arch_register.py` 为 477 行，低于 493 行上限。
- 所有注册和授权测试均在临时根运行。真实 bootstrap 和 rev23 注册由督导接续。rev23 需声明 `ratchet_inputs` 为 `io`，并将 `arch_ratchet` 归到 `service`。
- PowerShell 执行策略拦截了评审入口预检。证据与外层评审命令见 [施工报告](F:/codist/dispatch/C10-ARCH23/report-r1.md:1) 和 [阻塞记录](F:/codist/dispatch/C10-ARCH23/blocked.md:1)。