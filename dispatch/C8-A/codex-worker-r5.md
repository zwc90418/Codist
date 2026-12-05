C8-A r5 已完成，验收报告为 `STATUS: done`。见 [report-r5.md](F:/codist/dispatch/C8-A/report-r5.md:1)。

- 已删除永久例外和函数体哈希。`clock.py` 由 AST 校验三个时钟函数的结构，其余读钟点仍须登记。清单仅剩 8 条限期例外，rev20 全部放行，rev21 全部报到期。
- `utc_now_ms()` 恢复按 UTC 微秒截断到毫秒。固定时钟回归验证了毫秒和秒边界的输出与旧格式逐字节一致。`uuid7()` 仍取 `clock.now_ms()`。
- 定向测试 108 项通过，1 项因 Windows 符号链接权限跳过。`arch check` 前后均为 5 条错误、6 条警告，无新增 finding。5 条错误来自既有的 PRD pin 不一致和 `clock` 映射与归层问题。