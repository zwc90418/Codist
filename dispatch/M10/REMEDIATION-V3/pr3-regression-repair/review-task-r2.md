# PR #3 回归修复独立复审 r2

你是只读 reviewer。禁止修改仓库、禁止写 Git、禁止运行测试套件；可读文件与 `git diff`。只把复审正文写到指定输出文件。

## 本轮对象

- 上轮复审 P1：activation 锁前 `verified_events()` 与账本轮转并发时，可能把暂时缺失的 current 误报为 `E_SEGMENT_TAMPERED`。
- r2 改动：`src/codist/activation.py:99-110` 与 `tests/test_worker_contract.py:1470-1513`。
- 完整累计 diff 仍只含 `activation.py`、`tests/test_worker_contract.py`、`tests/fixtures/worker/budget/cases.json`。

## 必须回答

1. 锁前读失败后进入锁内权威复验，是否真正修复轮转竞态；是否可能吞掉真实损坏、改变错误优先级或绕过 capability/注册检查。
2. 新回归测试是否分别覆盖“瞬态恢复”“持锁冲突透传”“真实损坏仍拒绝”；测试本身有没有伪造实现细节或削弱断言。
3. 累计 diff 是否仍有上轮预算/Lifecycle 断言削弱或新增 P0/P1。
4. 仅允许保留 `Activation.test_c5` 与 `Teaching.test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged` 两条 base 既有失败。

## 输出

首行 `conclusion: pass | fail`，然后按 P0/P1/P2/P3 列 findings；无 finding 明确写 `findings=[]`。每条给 `file:line`、可复现理由与最小修法。
