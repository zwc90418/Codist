# 派工基线（督导写，worker 只读）

- 派工时刻：`report.md` / `blocked.md` / `codex-r*.md` 均不存在；`tests/test_review_record_gate.py` 不存在。
- 现状：PRD rev32 已注册（账本 seq242）；ARCH rev18 文件与真实 `@2` 评审记录已就绪但**未注册**（被本任务要修的注册门挡住）；仓库无其他并发 worker 在改 `src/`（前一个卡住的会话已 `session/cancel`，它没写过任何文件）。
- 只允许写：`src/codist/review_record_gate.py`（新）、`src/codist/prd.py`、`src/codist/arch_register.py`、`src/codist/milestones.py`、`src/codist/drawing_arch_pin.py`、`src/codist/review_checks.py`、`tests/test_review_record_gate.py`（新）、`dispatch/FIX-REGISTER-PINS/**`。
- 不 Git、不动 `ledger/`、`prd/`、`arch/`、`drawings/`、`reviews/`。
