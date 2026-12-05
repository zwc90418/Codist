只读复审 `dispatch/A1-DRW-0002/tools/run_steps_copy.py` 与 `dispatch/DRW-0002/dry-run.md`。不要跑测试、不要写盘。
上一轮 `dispatch/A1-DRW-0002/codex-r7.md` 的 P1×1 + P2×2 已处置：

1. 超时改为 `Popen(shell=True, stdin=DEVNULL, stdout=PIPE, stderr=PIPE,
   creationflags=CREATE_NEW_PROCESS_GROUP)`；捕获 `TimeoutExpired` 后 Windows 用
   `taskkill /F /T /PID` 杀整棵进程树，再 `communicate(timeout=10)`；若管道仍被后代
   持有则关闭本地管道不无限等。实测 `TIMEOUT=3` 跑 `time.sleep(300)`：3.3 秒返回
   `timeout`，错误行 `process tree killed`。
2. `refresh_progress()` 也走同一个 `run_bounded`（有界超时），异常不再中断整轮。
3. 存在 `bad`（超时或退出码不符）时 `main()` 返回 1；dry-run 记录 84 条实测 exit 0 +
   T01 C-09/T10 C-17 两条 `deferred`（全量套件由督导注册后跑），不再声称干跑跑了全量。
4. 卡点已用 DEVNULL 隔离复现：`test_confirm_refusal_does_not_create_missing_plan`
   单独跑 5.2 秒 OK；整轮卡住是 `codist.milestones confirm` 子进程继承 runner stdin
   等输入，不是图纸命令缺参数。

请核对这 3 条 P1/P2 是否闭合，并确认是否还有 P0–P2。首行输出
`VERDICT: pass|pass-with-notes|changes-requested; P0=n P1=n P2=n P3=n`，随后按
`文件:行号` 列 finding；没有就写 `P0/P1/P2/P3: none`。
