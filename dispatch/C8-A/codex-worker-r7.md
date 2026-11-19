C8-A r7 已完成。[`arch_clock.py`](F:/codist/src/codist/arch_clock.py:70) 先校验 `clock.py` 的文件身份、同名遮蔽、SHA-256 和语法，再扫描其余源码。`.PY` 和 `.Py` 均纳入扫描，诊断保留原拼写。8 条限期例外仍在 rev20 有效、rev21 全部过期。

定向测试 278 项通过、2 项因 Windows 权限不足跳过。模拟链接和真实 junction 用例通过。[测试证据](F:/codist/run/03-tests.out:359)

`arch check` 前后均退出 `2`，6 条阻断和 5 条告警逐项一致。4 条 `clock` 映射与归层错误留待督导 rev21 处理，另有既存的 PRD 钉版与 ratchet 阻断。[验收报告](F:/codist/dispatch/C8-A/report-r7.md:1)