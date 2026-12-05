只读复审 `F:\codist\drawings\DRW-0002.md` rev26 与 `dispatch/DRW-0002/dry-run.md`，以及
`dispatch/A1-DRW-0002/tools/run_steps_copy.py`。不要跑测试、不要写盘。

督导指出干跑 runner 卡住（20 分钟、CPU 0.9s）。已定位与修复：

1. 卡点：`tests.test_cli_exit.test_confirm_refusal_does_not_create_missing_plan` 里的
   `codist.milestones confirm` 子进程继承了 runner 的 stdin 管道，等待输入；手动用
   `stdin=DEVNULL` + 60s 超时可复现卡在同一用例。
2. runner 现在每个子进程 `stdin=subprocess.DEVNULL`、`timeout=120`、
   `capture_output=True`；`TimeoutExpired` 记 `exit=timeout` 并继续；已落盘的
   `run/dryrun/*.out` 直接复用（断点续跑，不从头重跑）。
3. 干跑不再执行 `unittest discover`：T01 C-09 / T10 C-17 两条全量套件步骤记
   `deferred`，由督导注册后跑；其余 84 步实测 exit 0。dry-run 的 rev26 表已按此重写。
4. r2 的两条 P1 与 P2 仍按 reviewer 说法成立：W-23→`ledger_core#LedgerError`
   （plan 缺段负例）、W-24→`ledger_core#verify_chain`（milestones 篡改链负例）、
   C-16 逐用例断言两个目标各自 `... ok` 且无 skipped；r6 已判 pass，本轮只改
   runner/干跑口径与签署时间。

请核对：runner 的 stdin/timeout/defer 是否真的消除“永远等输入”；84+2 的干跑口径是否
可接受；r2 的 P1/P2 是否仍闭合；是否还有 P0–P2。首行输出
`VERDICT: pass|pass-with-notes|changes-requested; P0=n P1=n P2=n P3=n`，随后按
`文件:行号` 列 finding；没有就写 `P0/P1/P2/P3: none`。
