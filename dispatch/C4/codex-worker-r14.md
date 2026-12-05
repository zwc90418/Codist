C4-r14 两条 P1 已修复。源码根或子目录是符号链接或 junction 时，时钟门按目录路径报 `E_ARCH_CLOCK_READ`，不进入链接目标；源码改由 Python 按编码声明解析，解码失败仍阻断。

- 真实 junction 退出 `2`，定位目录；普通目录和无声明 UTF-8 定位到 `leaf.py:2`，`unicode_escape` 定位到 `leaf.py:3`。真实符号链接因 `WinError 1314` 跳过，根和子目录的两类链接模拟测试均通过。
- 32 个定向模块退出 `0`：326 项通过，1 项跳过。真仓 `arch check` 退出 `0`，0 阻断、20 告警；扫描 100 个文件，12 次命中与 12 条登记逐位置一致。
- 候选字节、`arch_hash`、SHA-256 和允许清单均未变。四份证据已刷新，详见 [report-r14.md](F:/codist/dispatch/C4/report-r14.md:1)。未注册、签字、重建、运行全量套件或发起 Codex 评审。