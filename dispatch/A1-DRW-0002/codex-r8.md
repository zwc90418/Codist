VERDICT: changes-requested; P0=0 P1=1 P2=0 P3=0

- **P1 — 超时兜底仍可能无限阻塞。** [dispatch/A1-DRW-0002/tools/run_steps_copy.py:90](/F:/codist/dispatch/A1-DRW-0002/tools/run_steps_copy.py:90)：Windows 的 `communicate()` 使用后台线程读取管道；第二次超时后，读取线程仍可能持有缓冲流锁，此时主线程同步 `stream.close()` 会等待该锁。若后代未被杀掉且继续持有管道，runner 仍无法返回。第 46 行还未检查 `taskkill` 的退出码，第 94 行却无条件记录 `process tree killed`。需避免在超时路径同步关闭正在读取的缓冲流，并核实终止结果；普通 `sleep(300)` 的成功回收未覆盖这个分支。

上一轮闭合情况：P1 未完全闭合；两个 P2 的直接问题已修复——进度刷新异常已捕获，`bad` 非空返回 1。进度刷新仍受上述公共超时缺陷影响。

[dispatch/DRW-0002/dry-run.md:601](/F:/codist/dispatch/DRW-0002/dry-run.md:601) 与表格一致：84 条 `exit=0`、2 条 `deferred`，未声称全量通过。

P0/P2/P3: none。全程只读，未运行测试、未写盘。