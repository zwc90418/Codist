# FIX-REVIEW-ENTRY r2 修复报告

结论：Windows 评审入口不再把裸 `codex` 交给 `CreateProcess`；正常执行和 `--dry-run` 都使用解析出的绝对路径。

- `scripts/review_sandbox.py:36` 按 `codex.cmd` → `codex.exe` → `codex` 查找，只替换 argv 首项，其余参数顺序不变。输入路径错误仍为 `E_INPUT`（退出 2），找不到可执行文件或启动失败为 `E_EXEC`（退出 1）。
- `tests/test_review_sandbox.py:29` 覆盖 argv 替换、查找顺序、全部找不到，以及找不到可执行文件或干跑时不启动子进程。
- 6 项单测通过。实际干跑显示 `codex.cmd` 的绝对路径，未生成评审文件。裸命令复现 `FileNotFoundError: [WinError 2]`，是预期的对照结果。命令及证据见 `receipt-r2.md`。

未发起评审、未读或复制凭据、未使用 `shell=True`、未写 Git。
