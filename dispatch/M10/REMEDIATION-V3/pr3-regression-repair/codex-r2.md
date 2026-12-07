conclusion: fail

### P0

无。

### P1

- `src/codist/activation.py:105` — 轮转仍可能让锁前读取**成功返回缺失尾段的历史**。复现时让 `current.jsonl` 包含 DRW-0064 的激活事件，等 activation 枚举完段名后，让轮转完成归档改名和新建空 `current.jsonl`，暂停在更新 HEAD 前。此时读取沿用旧段名清单，读到空的 `current.jsonl`，旧 HEAD 又仍指向这个名字。`verified_events()` 因而成功返回缺少 foundation 的历史。合法省略 `--at` 的调用随即报 `E_FIELD_MISSING`，跳过加锁和复验。最小修法是在已有账本上把依赖 foundation 状态的时间拒绝移到锁内，继续在锁前处理纯输入校验和空仓库的无写入拒绝。用真实 `Ledger.rotate()` 和同步点覆盖这一交错。

### P2

- `tests/test_worker_contract.py:1479` — 瞬态恢复用例注入首读 `LedgerError`，后续走真实读取并核对完整事件序列。持锁用例也使用真实写锁，能捕获 `LedgerBusy` 类型被包装的回归。真实损坏用例写入了坏字节，但只断言错误码，锁前直接拒绝也能通过该分支。最小修法是用调用记录确认坏字节在持锁时被实际读取，并断言拒绝前后段文件和 HEAD 字节一致。
- `tests/test_worker_contract.py:1570`、`tests/fixtures/worker/budget/cases.json:23` — `Budget.test_c3` 原先覆盖正常轮、耗尽轮、下一轮恢复余额。三轮切到 3600 秒后都低于上限，耗尽状态泄漏到下一轮的回归可以漏检。`Budget.test_c2` 仍保留单轮超时和归零断言。最小修法是在 3600 秒预算下让第二轮超限，保留第三轮正余额断言，并顺延第三轮的时间。
- `tests/test_worker_contract.py:2703` — `Lifecycle.test_c7` 的两个错配分支仍断言 `E_STAGE_SKIP`，但调用指向 `isolated_root`，而 `_reject()` 在 `:2559` 取的是 `self.root` 的快照。被测调用若先写隔离账本再抛错，副作用断言仍会通过。最小修法是让前后快照读取被测调用使用的隔离副本。主路径的单次追加和幂等断言仍在。

### P3

无。

锁前抛出 `LedgerError` 的原始路径已修复。取得锁后会重读账本，持久损坏仍被拒绝。锁仍被占用时优先透传 `LedgerBusy`，持久性由后续取得锁的调用判定。`at` 的格式校验也提前到了读账本之前，因此格式错误与损坏同时存在时会先返回 `E_FIELD_OUT_OF_RANGE`。进入锁内并通过时间校验后，capability 检查和精确版本注册检查仍会执行。

累计 diff 仅涉及约定的三个文件，`git diff --check` 通过。两份现有 r2 全量日志均记录 183 个用例、1 个跳过，失败只有允许保留的 `Activation.test_c5` 和 `Teaching.test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged`。本次复审未运行测试。