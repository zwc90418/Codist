STATUS: blocked

# C10-ARCH23 R2 施工报告

代码修复完成，七组定向测试共 80 项通过。独立 astra 复审启动时因 `failed to initialize in-process app-server client`（Windows 拒绝访问，os error 5）退出 1，待督导在外层会话复审。详见 `run/15-r2-review-attempt.out`。

## 修复与回归

- **P1-1**：`check` 和 `register` 按基线文件来源 revision 复核 `grant.recorded#<seq>`，核对事件类型、序号、角色、ARCH 对象、版本范围、到期和后续撤销。授权失效时在审批引用处报 `E_ARCH_RATCHET_GROWTH`，原有五条 `operator@…` 审批沿用兼容规则。测试覆盖注册后到期和三种撤销引用，以及旧授权跨 ARCH revision 复用。
- **P2-1**：移除 rev22 临时投影，模块完备性和导入层级直接读取真实 ARCH 块。新增临时仓测试验证已注册 rev22 仍报告漏登记模块及其导入。
- **P2-3**：仅改审批引用、额度不变时由工作区基线哈希拒绝。并发测试在候选预检通过后推进父版，注册锁内重读后拒绝旧授权，并验证账本与候选快照无写入。

## 验证收据

| 收据 | 结果 |
|---|---|
| `run/11-r2-targeted-tests.out` | 最后一次执行通过 80 项，退出 0。文件保留了首次执行中未登记错误码导致的失败。最终沿用既有 `E_ARCH_RATCHET_GROWTH`。 |
| `run/12-r2-rev22-check.out` | 退出 2。`ratchet_inputs` 未映射报 1 条 `E_ARCH_MODULE_UNMAPPED` 和 2 条 `E_ARCH_LAYER_IMPORT_INPUT`。真实 rev22 的 domain 归层额外暴露 3 条 `E_ARCH_LAYER_IMPORT`，分别指向 `arch_snapshot`、`clock`、`ledger_store`。保留 4 条棘轮告警和 1 条预算告警。 |
| `run/13-r2-rev23-draft-check.out` | 退出 2。唯一阻断为缺 bootstrap grant 的 `E_ARCH_RATCHET_GROWTH`，另有 1 条既有预算告警。rev23 获得授权并注册后，正式稿的 `arch check` 应恢复退出 0。 |
| `run/14-r2-lines-and-diff.out` | `arch_ratchet.py` 331 行，`arch_register.py` 476 行，`ratchet_inputs.py` 34 行。已记录只读 `git diff --stat`，`git diff --check` 通过。 |

实仓操作限于只读检查。P2-2 的真实 bootstrap 授权及 rev23 注册由督导接续。

## R3 修复与验证

- **P1**：首次建锚与正向变更逐条绑定基线中非 `operator@…` 的审批引用。复用时从首次注册快照和前一注册版本重算 canonical reason，核对基线路径、哈希、额度变化及授权事件顺序，并继续检查到期与撤销。bootstrap 保留既定的 `changes: []` 格式。
- **P2**：锁内棘轮复核拒绝注册时清空预检 warnings。回归测试在预检产出 `W_ARCH_RATCHET_APPROVED` 后追加撤销事件，验证回执清空 warnings 且注册没有写入快照或事件。
- **P2**：回滚分别核验本轮 grant 的父哈希、目标哈希及额度变化，以及历史基线的原审批引用。回归覆盖两类历史引用和三类错误授权。

| 收据 | 结果 |
|---|---|
| `run/16-r3-targeted-tests.out` | 指定七组测试 84 项通过，退出 0。 |
| `run/17-r3-rev23-draft-check.out` | 退出 2。唯一阻断为缺 bootstrap grant 的 `E_ARCH_RATCHET_GROWTH`，另有既有预算告警。 |
| `run/18-r3-lines-and-diff.out` | `arch_ratchet.py` 354 行，`arch_register.py` 476 行。`git diff --check` 通过。 |
| `run/19-r3-review-attempt.out` | astra 只读复审在初始化 app-server client 时被 Windows 拒绝访问（os error 5），退出 1。待督导在外层会话复审，详见 `blocked.md`。 |
| `run/20-r3-rollback-tests.out` | 既有回滚测试 12 项通过，退出 0。 |
