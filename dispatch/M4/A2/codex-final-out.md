验证限制：环境无可用 Python 解释器，pytest 未能启动；以下为静态调用链复核。

**P0**

- 无；`dispatch.py:413-415`、`milestones.py:557-562`、`closure.py:549-557`、`arch_impact.py:944-947`/`1174-1180` 均使用 `verified_events()`，`ledger_core.py:505-527` 会拒绝坏哈希或非法 `payload.schema`，且 `dispatch.py:436-444` 在调用 worker 前执行门禁。
- 无；无账本时 `ledger_store.py:130-166` 返回空事件，存在账本但缺段、断链或 payload 非法则抛出 `LedgerError`，不会按“无生效点”放行。

**P1**

- 无；唯一直接使用 `events()` 的门相关点是 `closure.py:583`，仅为已通过 `closure.py:566-570` 验证读取后的锁内幂等复检；`prd.py:142-169`、`267-269` 通过 `find_event()` 走原始读取，但属于写路径/幂等与版本冲突检查，不喂给影响面判定，最终追加仍经 `ledger_store.py:255-265` 的链校验。
- 无；`drawing_arch_pin._drawing_modules` 在 `drawing_arch_pin.py:147-169` 对非法 modules 返回 `None`，`arch_impact.py:986-992` 按无法确认处理并阻断。

**P2**

- 无；本轮未发现新的 P2。

P0=0 P1=0 P2=0 ACCEPT