# C10-ARCH23 R1 施工报告

实现与离线验证完成。独立评审等待督导从外层会话发起。评审启动器的预检被 PowerShell 执行策略拦截，诊断见 `run/10-review-attempt.out`。

## 改动与接口

- `src/codist/arch_ratchet.py` 的 `parse_marker`、`load_registered_anchor` 和 `check_repository` 校验单行 marker、已注册 ARCH 快照和固定基线 SHA-256。候选额度变化需要有效的 `grant.recorded`，其规范化 `reason` 绑定父基线、目标 revision、路径、摘要及额度差异。
- `src/codist/arch_register.py` 让 `check` 与 `register` 共享判据，注册在账本锁内重新验证父版和授权，再写 ARCH 快照并追加事件。同版同字节重放返回 `already: true`。
- `src/codist/ratchet_inputs.py` 提供 `read_baseline_bytes`、`read_text`、`hash_bytes`、安全路径解析和目录枚举。ARCH 仍使用 `codist/arch@4`，授权和注册沿用账本已有事件形状。
- `src/codist/arch_snapshot.py` 的重建收据纳入孤儿 ratchet 快照。重建核验已注册标记指向的固定基线。

## 验收与拒绝用例

- 临时根覆盖 46 条基线与 5 条既有审批的 bootstrap、`400 → 401` 的有授权与无授权路径，以及超过新额度的拒绝。
- 拒绝伪造或跨清单的审批引用、错误 revision／路径／父子 SHA、重复或非规范变化、过期与撤销、固定文件删除或换字节，以及工作区同时修改 ARCH 与基线。
- 拒绝缺失、重复、格式错误、围栏内和越界的 marker，以及已注册版本的散文改写。并发不同快照仅一项成功，父版在额度相同时推进也会使旧授权失效。

| 收据 | 结果 |
|---|---|
| `run/01-before-tests.out` | 改动前 66 项定向测试通过 |
| `run/06-after-tests.out` | 改动后 107 项通过，含 10 项新增测试及回滚、E2E、事件形状回归 |
| `run/02-before-arch-check.out`、`run/05-after-arch-check.out`、`run/07-warning-compare.out` | rev22 退出 0，四条 `W_ARCH_RATCHET_APPROVED` 和一条既有预算警告的完整输出逐字节相同 |
| `run/08-lines.out`、`run/09-git-readonly.out` | `arch_register.py` 477 行（上限 493），`arch_ratchet.py` 320 行（目标 180–300，上限 400），`ratchet_inputs.py` 34 行。Git 检查为只读，`diff --check` 通过 |

## 未决

- rev22 的诊断对已注册稿采用临时模块映射。督导准备 rev23 时，正式声明 `ratchet_inputs` 为 `spec-arch/io/existing`，并把读取 I/O 边界的 `arch_ratchet` 归到 `service`。模块声明与归层变化提供 `REQ-94` 评审范围。
- 本轮注册、授权及并发用例均使用临时根。真实 bootstrap、rev23 注册及独立评审由督导接续。任务范围内只执行定向套件。

STATUS: blocked
