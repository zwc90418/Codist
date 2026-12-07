# PR #3 回归修复轮：activation 接线与 worker 契约夹具

你是本仓施工 worker。本班只在独立工作树内修复 PR #3 已证实的新增回归，不碰主工作树、不写 Git、不写督导运行时状态。

## 授权与边界

- 操作员 2026-12-07T06:51:33-05:00 授权：官方督导不能合法承接本轮时，可用独立会话降级派修，但不得影响后续督导继续派工。
- 本班是修复实施，不是新需求设计；不得改 PRD/ARCH/图纸/账本/注册表/评审报告，不得改 `submit.py` 的严格 review 绑定，不得改 `ledger_store.py` 的全局锁创建语义，不得回退 `worker_runtime.py` 的 code 3600 秒实验值。
- 只允许写：
  - `src/codist/activation.py`
  - `tests/test_worker_contract.py`
  - `tests/fixtures/worker/budget/cases.json`
  - `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/*.out`
  - `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/repair-draft.md`
  - `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/blocked.md`
- 其它路径一律只读。不得写 `report.md`、`receipt.json`、`code-bundle.json`、`task.diff`、`review-*.json`、`run/supervisor/**`、`run/inbox/**`、`ledger/**`。
- 不运行全仓 `unittest discover`；只跑下面列出的定向套件。不调用嵌套 codex/评审 worker。

## 已证实事实

1. `src/codist/activation.py:85-109` 在 `store.locked()` 内才做 `at` 校验；`src/codist/ledger_store.py:355-358` 的锁创建会先 `mkdir(ledger)`。因此缺 `--at` 或非法无时区 `at` 被拒后，`ledger/` 目录仍已创建。
2. `src/codist/activation.py:108-109` 统一捕获 `LedgerError`，把 `LedgerBusy`（`src/codist/ledger_core.py:364-368`）错包成 `ActivationError`，破坏可重试冲突的类型语义。
3. `src/codist/worker_runtime.py:21` 的 code 默认轮次预算已由操作员授权从 120 改为 3600；`tests/test_worker_contract.py:1133-1140,1500-1547` 与 `tests/fixtures/worker/budget/cases.json` 仍按 120/0.5 秒断言。
4. `tests/test_worker_contract.py:2639-2648` 的 Lifecycle c7 先在同一个账本写入两条与正常 review 不匹配的 `review.requested`，随后期望正常 `begin_code_review()` 成功。`submit.py` 的严格绑定是正确行为，错的是夹具隔离。

## 要做的事

### A. 先保存红证据

在改任何实现前，逐条运行并保存原始输出：

- `tests.test_worker_contract.Activation.test_cli_activate_missing_required_flags`
- `tests.test_worker_contract.Activation.test_validation_and_dry_run_do_not_write`
- `tests.test_worker_contract.Activation.test_lock_contention_keeps_one_activation`
- `tests.test_worker_contract.Budget.test_c2`
- `tests.test_worker_contract.Budget.test_c3`
- `tests.test_worker_contract.Budget.test_c4`
- `tests.test_worker_contract.Events.test_round_limit_defaults_cover_all_worker_types`
- `tests.test_worker_contract.Lifecycle.test_c7`

输出放 `dispatch/M10/REMEDIATION-V3/pr3-regression-repair/run/NN-<name>-red.out`，记录实际命令、退出码与 SHA-256。不得先改实现再补红证据。

### B. 修 activation

- 在 `activation.py` 恢复锁前纯校验：非空 `at` 先做 ISO-8601/时区校验；通过只读事件视图预判是否已有 DRW-0064 foundation；尚无 foundation 且直接调用未提供 `at`/`_planned_at` 时，在加锁前报 `E_FIELD_MISSING`；pre-foundation 的 future tolerance 也在锁前预检。
- 锁内仍重复校验，避免预检与写入之间的竞态。
- 先 `except LedgerBusy: raise`，再捕获其它 `LedgerError` 转 `ActivationError`。
- 不得用修改 `ledger_store.py` 全局锁语义的方式掩盖问题。

### C. 修测试夹具

- 预算断言随已授权的 3600 默认值更新；`remaining_minutes` 按真实时长重算。
- `Budget.test_c2` 必须继续覆盖 timeout：使用显式小预算夹具或 monkeypatch 当前测试的 code 默认值，不得只把期望改成 `returned` 而丢失超时覆盖。
- Lifecycle c7 把冲突 `review.requested` 用例隔离到独立临时账本，或放到正常 review 完成之后；保留正常路径与严格冲突拒绝两组断言，不放宽 `submit.py`。

### D. 复验

1. 重跑 A 中 8 个定向用例，保存 `NN-<name>-green.out`。
2. 跑 `tests.test_worker_contract` 全套，保存 `NN-worker-contract-full.out`。
3. 已知 base 既有失败仅允许保留这两条：
   - `Activation.test_c5`
   - `Teaching.test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged`
   若出现其它失败/错误，必须继续修或在 `blocked.md` 写精确阻塞。
4. 跑 `git diff --check`（只读检查）与 `git status --short`，确认实际写集只含允许路径。

## 交付

只写 `repair-draft.md`，首行 `STATUS: partial | done | blocked`，包含：

- 每条红/绿命令、退出码、输出路径、SHA-256；
- 每个生产改动的 `file:line` 与理由；
- 测试夹具改动为何不削弱断言；
- 全套 `test_worker_contract` 的精确剩余失败标签；
- 实际写集与未触碰路径；
- 明确“未写 Git、未写督导运行时状态”。

若无法在允许写集内闭合，写 `blocked.md`（首行 `STATUS: blocked`）并停止，不扩大范围。
