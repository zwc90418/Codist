c3 断言已收紧。当前图纸的 `revision` 和 PRD 的 `id`、`rev`、`hash` 必须匹配账本中 `DRW-0015` 按事件序的最后一条 `drawing.validated`。rev2 历史样本、哈希比对和 CLI 退出码断言均保留。[测试代码](F:/codist/tests/test_audit_fixes.py:1172)

`UpstreamPin` 修改前后各 6 项通过。模拟回退到 rev2 时，旧断言通过，新断言因 `2 != 3` 失败。[测试输出](F:/codist/dispatch/C9-A/run/14-c3-r2-after.out:1) · [回退证据](F:/codist/dispatch/C9-A/run/14-c3-r2-rollback-after.out:1)

ASTRA 复审启动和重试均被拒绝访问，`codex-r2.md` 仍为空。`report.md` 待复审确认 P0/P1 清零后生成。外层 PowerShell 的复审命令已记录。[复审题目](F:/codist/dispatch/C9-A/review-task-r2.md:1) · [阻塞记录](F:/codist/dispatch/C9-A/blocked.md:1)