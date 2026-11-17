VERDICT: changes-requested; P0=0 P1=0 P2=1 P3=1

- **P2** — [dispatch/A1-DRW-0002/tools/run_steps_copy.py:58](/F:/codist/dispatch/A1-DRW-0002/tools/run_steps_copy.py:58)：`taskkill` 超时或启动失败时，兜底 `proc.kill()` 只杀直接进程，却返回 `True`，导致第 102 行仍记录 `process tree killed`。后代可能存活，回收收据失真。应保留整树回收失败状态，单独记录直接进程的终止结果。
- **P3** — [dispatch/DRW-0002/dry-run.md:509](/F:/codist/dispatch/DRW-0002/dry-run.md:509)：仍写每个子进程使用 `capture_output=True`，与当前临时文件重定向实现不符，应同步修正文案。

上一轮 P1 的缓冲流锁无限阻塞路径已消除，进度刷新也使用同一执行函数；但终止结果如实记录仍有上述 P2。`bad` 时返回 1、84 条 `exit=0` 加 2 条 `deferred` 的口径均已确认。

P0/P1: none。全程只读，未跑测试、未写盘。