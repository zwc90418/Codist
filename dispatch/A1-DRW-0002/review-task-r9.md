只读复审 `dispatch/A1-DRW-0002/tools/run_steps_copy.py` 与 `dispatch/DRW-0002/dry-run.md`。不要跑测试、不要写盘。
上一轮 `codex-r8.md` 的 P1（超时兜底仍可能无限阻塞）已重做：

1. 不再用 `communicate()`/PIPE：子进程 stdout/stderr 直接重定向到
   `tempfile.TemporaryFile()`，主线程只 `proc.wait(timeout=120)`；超时后
   `taskkill /F /T /PID`（检查返回码），再 `proc.wait(timeout=10)`。没有后台读线程、
   没有缓冲流锁，也没有超时路径里的 `stream.close()`。
2. 超时记录 `process tree killed` / `kill FAILED` 按 taskkill 返回码写，不无条件声称成功。
3. 已用“孙进程 sleep(300)”夹具实测：`TIMEOUT=3` 时 3.2 秒返回 `timeout`，进程树被回收；
   普通 `sleep(300)` 同样 3.2 秒返回。`refresh_progress()` 也走同一有界执行。
4. dry-run 文本已改成“只跑图纸单条命令；全量 discover 由督导注册后跑；84 exit 0 +
   2 deferred”；runner 有 bad 时返回 1。

请核对 P1 是否闭合，并确认是否还有 P0–P2。首行输出
`VERDICT: pass|pass-with-notes|changes-requested; P0=n P1=n P2=n P3=n`，随后按
`文件:行号` 列 finding；没有就写 `P0/P1/P2/P3: none`。
