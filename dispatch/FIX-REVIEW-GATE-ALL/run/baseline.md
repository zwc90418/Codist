# 派工基线（督导写，worker 只读）

- 派工时刻（本文件写入前）：`report.md` 不存在，`blocked.md` 不存在，`codex-r*.md` 不存在，`gates.log` 不存在（0 行）。
- 仓库 HEAD 之外的已知改动：PRD rev32 已注册并提交（`4bd3c89`）；`arch/ARCH-0001.md` 仍钉 PRD rev31 → `arch check` 报 `E_ARCH_PRD_NOT_LATEST`（下一个任务处理，本轮不许消）。
- 本任务只允许写：`src/codist/review_record_gate.py`（新）、`src/codist/prd.py`、`src/codist/arch_register.py`、`src/codist/milestones.py`、`src/codist/drawing_arch_pin.py`、`tests/test_review_record_gate.py`（新）、`dispatch/FIX-REVIEW-GATE-ALL/`。
