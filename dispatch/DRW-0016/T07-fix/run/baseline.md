# 派工基线（督导写，worker 只读）

- 派工时刻：2026-11-14 15:5x +08:00；轮次：`DRW-0016/T07-fix`（fix-only，只改一个探针文件）
- 事实：T07 的 C-01 探针现在 exit 0（应 1）；`closure_model.py:290-318` 要求 red 步骤要么保持红、要么有同命令的绿灯配对；T07 没有配对。
- 派工时不存在：`dispatch/DRW-0016/T07-fix/report.md`、`blocked.md`、`codex-r*.md`、`run/gates.log`。
- 基线：全量 2749 tests OK（其余门全 0）；账本 240 条。
