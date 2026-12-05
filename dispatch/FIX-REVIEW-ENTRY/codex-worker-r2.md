已修复 Windows 评审入口：按 `codex.cmd` → `codex.exe` → `codex` 查找，使用首个匹配的绝对路径，其他参数顺序不变。输入路径错误仍返回 `E_INPUT`（2）；找不到 Codex 或启动失败返回 `E_EXEC`（1）。

使用 Python 3.12.9 验证：6 项单测通过；`--dry-run` 打印了 `codex.cmd` 的绝对路径，未生成评审文件；裸 `codex` 按预期复现 `[WinError 2]`。

报告和证据索引已写入 `dispatch/FIX-REVIEW-ENTRY/report-r2.md:1` 与 `dispatch/FIX-REVIEW-ENTRY/receipt-r2.md:1`。未发起评审，未写 Git。