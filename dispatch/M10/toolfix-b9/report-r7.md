# b9-r7 · 里程碑确认时钟

主判据 62 例全过，两组变异均命中原断言。补跑的注册套件有 4 例仍要求显式注入时忽略 `--now`，与本轮契约冲突。

## 修改

- `src/codist/milestones.py:783` 复用 `arch_impact.clock_arg`，解析成功时把带偏移的 `datetime` 交给事务。影响面门接收 `now=now or None`。移除 CLI 的 `validate_append_at` 提前拒绝后，缺时钟和坏时钟在需要判定授权时由影响面门返回 `E_MS_ARCH_HOLD`。
- `src/codist/registration_transaction.py:208` 接收可选的 `moment`，在事务中保存该时点，缺省时在持锁后读取墙钟。收据门和事件 `at` 均从事务取时点，见第 129、187 行。
- `tests/test_milestones_confirm.py:297` 走真实确认入口和已验证的账本读取，断言 `milestones.confirmed.at` 逐字等于 `2026-11-08T21:00:00-05:00`。修复前该断言实测失败，账本写的是墙钟。

## 验证

| 命令 | 实际结果 |
|---|---|
| `python -X utf8 -m unittest tests.test_audit_impact_grant_gate tests.test_audit_impact_channel tests.test_arch_impact_channel tests.test_milestones_confirm tests.test_milestones` | 62 例，退出 0 |
| `python -X utf8 -m unittest tests.test_registration_transaction tests.test_registration_r4` | 37 例，4 例失败，退出 1 |
| `python -X utf8 -m unittest tests.test_registration_transaction` | 19 例，退出 0 |
| `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` | 退出 0，报告 planned 模块已落盘和预算未校准两条告警 |
| `git diff --check` | 退出 0 |

变异在独立 Python 进程中加载修改后的源码，真实 CLI 和临时账本照常运行。源码文件字节保持原样，之后复跑主判据仍为 62 例全过。

| 变异 | 实际结果 |
|---|---|
| 影响面门改回 `now=tx.moment.isoformat()`。把墙钟固定在授权有效期内。 | 授权门的缺时钟、naive 两例和通道组的 naive 一例均因 `0 != 2` 失败。另分别执行缺时钟、naive、不可解析字符串三种输入，CLI 均退 0，均输出 `gate=grant` 并写盘。变异测试退出 1。 |
| 事务调用改成 `moment=None`。 | 确认成功，新增测试对 `at` 的逐字断言失败。实际 `2026-12-04T08:52:01.149904+00:00`，期望 `2026-11-08T21:00:00-05:00`。变异测试退出 1。 |

## 补跑冲突

`tests/test_registration_r4.py:36` 的共用夹具同时传入 `--now BEFORE` 并把墙钟设到较晚的 `AFTER`。r7 按 `BEFORE` 判定并入账，以下断言仍要求旧墙钟语义。

- `test_g7_plan_uses_locked_clock_for_gate_and_append`（第 244 行）期望按 `AFTER` 启用收据门并退 2，实际按 `BEFORE` 确认成功。
- `test_plan_grant_expires_under_lock`、`test_plan_grant_revoked_after_tick_is_rejected`（第 283、292 行）期望按 `AFTER` 拒绝代签，实际注入时点早于到期和撤销，均确认成功。
- `test_plan_delegation_accepts_bound_receipt`（第 308 行）期望事件 `at` 为 `AFTER`，实际为 `BEFORE`。

督导的实际代签调用不传 `--now`（`src/codist/supervisor.py:157`）。仅在独立验证进程中让历次里程碑调用按这个入口传参，保留 R4 全部断言，18 例均通过。仓内 R4 夹具及断言保留。建议 `propose(fix-only)`，按 r7 契约确认 R4 的显式注入预期，并让锁内墙钟用例覆盖无 `--now` 的调用。

Git 操作均为只读。

STATUS: blocked
