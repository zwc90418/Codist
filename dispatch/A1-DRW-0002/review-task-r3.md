只读复审 `F:\codist\drawings\DRW-0002.md` rev26（`codist/drawing@7`）与 `dispatch/DRW-0002/dry-run.md`。不要跑测试、不要写盘。
上一轮 `dispatch/A1-DRW-0002/codex-r2.md` 的 P1×2 + P2×1 + P3×1 已处置：

1. W-23 改接 `ledger_core#LedgerError`（plan --check 的账本错误路径；副本里删
   `ledger/current.jsonl` 后真入口退 2、stderr 首行 `E_SEGMENT_TAMPERED`）；
   W-24 接 `ledger_core#verify_chain`（milestones 的 `verified_events` 路径；篡改一条
   事件 hash 后真入口退 2、首行 `E_SEGMENT_TAMPERED`）。两条负例都在
   `tests/test_negative_cli.py` 里起子进程跑真入口，不是另跑 ledger CLI。
2. 干跑完成：`dispatch/DRW-0002/dry-run.md` 有 `### 逐步骤结果（86/86…）` 表，86 步
   cmd/exit/摘要；T01 C-09/T10 C-17 在修正 `test_cli_exit` 副本夹具后复跑
   `Ran 3030 tests ... OK`，两条记 exit 0。确认时间会按落盘时刻重签。
3. C-16 现在逐行断言两个目标用例各自以 `... ok` 收尾；一个 ok、另一个 expected failure
   不会通过。
4. P3：正文与测试 docstring 已写明 portability 是任意行 `E_PORT_*`（首行是计数），其余负例
   是首行码。
本轮只改了测试当前态与收据，没有改任务/scope/AC。请核对上一轮 2 P1 + 1 P2 + 1 P3 是否
闭合，并检查是否还有 P0–P2。首行输出
`VERDICT: pass|pass-with-notes|changes-requested; P0=n P1=n P2=n P3=n`，随后按
`文件:行号` 列 finding；没有就写 `P0/P1/P2/P3: none`。
