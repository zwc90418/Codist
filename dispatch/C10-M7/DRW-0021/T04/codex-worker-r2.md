已修复 DRW-0021/T04 r2 的 4 条 P1 和 1 条 P2。

- 干跑在临时副本中执行。c4 用真实子进程向九个受保护目录写入，触发 `E_DRY_RUN_WROTE_REPO`。临时根已清理，真实仓库的 Git 状态和 1868 个文件的 SHA-256 前后一致。[c4 日志](F:/codist/dispatch/DRW-0021/T04/run/r2-AC-169-c4.out:7)
- 写权 runner 和公开 `once` 干跑调用均返回 `E_CAPABILITY`，runner 执行零次。同图同版已注册时，即使传入更早的 `at`，也返回 `E_DRY_RUN_LATE`。
- 每个任务都必须有边界和至少一条判据映射。空数组或漏任务返回 `E_FIELD_MISSING`，缺口列表允许为空。

`DryRun` 及 c1–c5 逐项通过，派发事件测试 39 项通过，指定回归 321 项通过。r2 已追加到收据，保留 r1。[r2 收据](F:/codist/dispatch/DRW-0021/T04/receipt.md:42)

STATUS: done