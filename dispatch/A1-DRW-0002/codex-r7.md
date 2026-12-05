VERDICT: changes-requested; P0=0 P1=1 P2=2 P3=0

- **P1 — 超时仍可能无限等待。** `dispatch/A1-DRW-0002/tools/run_steps_copy.py:117`：Windows 下 `shell=True` 超时仅杀掉 shell；Python 随后无超时地调用 `communicate()`。若后代进程仍持有 stdout/stderr 管道，外层 `TimeoutExpired` 捕获不会及时执行。`DEVNULL` 能切断继承的输入等待，但不能保证 runner 有限时间返回。需要终止整个进程树，并限制输出收集时间。

- **P2 — 进度刷新超时会中断整轮。** `dispatch/A1-DRW-0002/tools/run_steps_copy.py:112`：`refresh_progress()` 位于 `try` 外，其 120 秒超时会直接退出，既不记录该步 `timeout`，也不继续或写最终结果。需纳入超时处理。

- **P2 — 失败仍返回成功。** `dispatch/A1-DRW-0002/tools/run_steps_copy.py:170`：即使 `bad` 包含超时或退出码不符，runner 仍返回 0。应在存在失败时返回非零，避免调用方误判成功。

核对结果：图纸、表格与输出文件的命令一致，确为 **84 条 `EXIT: 0` + 2 条 `deferred`**。作为明确留待督导补跑的干跑记录，这一口径可接受，但不代表全量回归通过。图纸哈希匹配，干跑文件时间早于签署时间。

r2 的 W-23/W-24 接线及负例、C-16 两个目标分别断言 `ok` 且无 `skipped`，修复仍在；未发现这些修复回退。文档“等待 stdin”的根因结论尚不充分：已述 `DEVNULL` 下仍卡住，只能确认卡点。

全程只读，未运行测试、未写盘。