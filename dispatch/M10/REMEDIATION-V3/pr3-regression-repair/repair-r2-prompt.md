# PR #3 回归修复轮 r2：修复 activation 锁前读取的轮转竞态

你是同一修复轮的 worker。继续只在上次允许的写集内工作，不写 Git、不写督导运行时状态。

## 复审 finding（已裁定成立）

- `src/codist/activation.py` 锁前调用 `store.verified_events()` 判断 DRW-0064 foundation。
- `Ledger.rotate()` 会先 rename `current.jsonl` 到 archive，再 touch 新 current；锁前读恰好落在中间窗口时，`_segments()` 会把暂时缺失的 current 报成 `E_SEGMENT_TAMPERED`。
- 这绕过了本应在锁内等待/复验的路径，也可能把可重试并发误报成篡改。复审等级 P1。

## 要做的事

1. 先新增一条 Activation 回归测试，模拟第一次锁前 `verified_events()` 抛 `LedgerError`（轮转瞬态），锁内复读返回真实事件；保存红证据。
2. 修 `activation.py`：锁前只读失败时不得直接冒泡成最终 `ActivationError`；应进入锁内由 `store.check_explicit_at()` / `store.monotonic_writes()` / `store.verified_events()` 的既有权威路径复验。真实损坏仍须由锁内读取拒绝，不得吞掉。
3. 不改 `ledger_store.py`、`ratchet_inputs.py` 或全局锁语义。
4. 重跑上轮 8 个定向用例、新竞态用例与 `tests.test_worker_contract` 全套；仍只允许保留两条 base 既有失败。
5. 更新 `repair-draft.md`，追加 r2 的红/绿证据与改动说明。

## 允许写集

- `src/codist/activation.py`
- `tests/test_worker_contract.py`
- `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/*.out`
- `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/repair-draft.md`

不得改预算夹具、`submit.py`、`worker_runtime.py` 或其它文件。
