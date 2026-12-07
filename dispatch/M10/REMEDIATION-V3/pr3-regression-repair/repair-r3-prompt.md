# PR #3 回归修复轮 r3：消除锁前 foundation 判断竞态并补强测试

你是同一修复轮的 worker。继续只在允许写集内工作，不写 Git、不写督导运行时状态。

## 复审 r2 结论（已裁定成立）

### P1

即使锁前 `verified_events()` 不抛错，`Ledger.rotate()` 仍可能在“段名已枚举、current 已替换、HEAD 未更新”的窗口让它成功返回缺失 foundation 的历史。若此时合法调用省略 `--at`，旧代码会在锁前误报 `E_FIELD_MISSING`。

**最小修法**：删除锁前 foundation 读取/判断。锁前只保留纯输入校验；仅当 `store.dir` 不存在时，用 `_check_legacy_at(...)` 做无写入拒绝。只要账本目录已存在，`store.check_explicit_at()`、`store.monotonic_writes()`、`_check_legacy_at()` 全部在锁内执行。

### P2（本轮一并补强）

1. 真实损坏用例要记录并断言坏字节是在持锁状态被读取，且拒绝前后 current 段与 HEAD 字节不变。
2. `Budget.test_c3` 要保留“正常轮 → 耗尽轮 → 下一轮恢复正余额”覆盖：在 3600 秒预算下让第二轮超限，第三轮仍为正余额并顺延时间。
3. `Lifecycle.test_c7` 的隔离账本拒绝用例，前后快照必须读取同一个 `isolated_root`，不能继续用 `self.root` 快照。

## 要做的事

1. 先新增 P1 回归测试：真实注册目标图并追加真实 DRW-0064 foundation 激活；模拟首次锁前读成功但返回不含 foundation 的历史，锁内读返回完整历史；省略 `--at` 的激活应成功。保存红证据。
2. 按上述最小修法改 `activation.py`，保存绿证据。
3. 补强三条 P2 测试与预算夹具。
4. 重跑全部定向用例与 `tests.test_worker_contract` 全套；仍只允许保留两条 base 既有失败。
5. 更新 `repair-draft.md`，追加 r3 红/绿证据与改动说明。

## 允许写集

- `src/codist/activation.py`
- `tests/test_worker_contract.py`
- `tests/fixtures/worker/budget/cases.json`
- `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/*.out`
- `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/repair-draft.md`

不得改 `ledger_store.py`、`ratchet_inputs.py`、`submit.py`、`worker_runtime.py` 或其它文件。
