r2 仍有 **3 条 P1**，涉及只读执行、派发入口和注册时序。

- **P1 · AC-169/c2、c4：runner 仍能写真实仓库。** 子进程的 `cwd` 确实在临时副本，但它继承宿主写权限。命令若使用真实仓库的绝对输出路径，写入可以成功；生产代码前后只扫描副本的九个目录及 prompt 路径，真实根文件和受保护目录的变化都不会触发 `E_DRY_RUN_WROTE_REPO`。c4 确实用子进程写了九个目录，也验证了临时根清理，但九次写入均使用副本相对路径。应在进程权限层隔离真实仓库，并用夹具原根的文件验证写入被拒、内容不变。[dispatch.py:319](F:/codist/src/codist/dispatch.py:319) · [dry_run.py:222](F:/codist/src/codist/dry_run.py:222) · [test_worker_contract.py:3468](F:/codist/tests/test_worker_contract.py:3468)
- **P1 · W-15：公开 `once` 仍可跳过干跑检查。** `once(dry_run=True)` 已返回 `E_CAPABILITY`，runner 调用数为零。但同一公开函数仍接受模块级令牌，并且只检查传入的账本非空。持有该令牌的调用方可自行指定真实根和账本，使 runner 在真实根执行，跳过临时副本、注册检查与写入检测。公开入口应无条件拒绝干跑三轴，由 `dry_run.run` 在完成隔离后调用内部派发函数。[dispatch.py:618](F:/codist/src/codist/dispatch.py:618) · [dispatch.py:721](F:/codist/src/codist/dispatch.py:721)
- **P1 · AC-169/c3：注册与回报落盘之间仍有竞态。** 已存在同版 `drawing.validated` 时，回填更早的 `at` 确实会收到 `E_DRY_RUN_LATE`。但最后一次查账与替换回报文件之间没有持注册锁。如果注册在这两步之间完成，干跑仍会在注册后新建或覆盖回报并返回成功。应让最终查账和回报替换共用注册锁，并覆盖这一并发顺序。[dry_run.py:236](F:/codist/src/codist/dry_run.py:236) · [drawing.py:475](F:/codist/src/codist/drawing.py:475)

**其余核对。** `ledger/` 随副本复制，收口历史从副本读取，派发生命周期写独立临时账本。成功回报写入真实根的 `dispatch/<图>/dry-run.md`。任务边界和判据映射拒绝空表、漏任务和无判据任务，允许 `gaps=[]`。这些结论来自只读代码核对及现有 r2 日志。[dry_run.py:83](F:/codist/src/codist/dry_run.py:83) · [dispatch.py:678](F:/codist/src/codist/dispatch.py:678) · [test_worker_contract.py:3543](F:/codist/tests/test_worker_contract.py:3543)

**P2 · 错误码对照仍有一处未同步。** r2 实现和测试符合本轮指定口径：写权 runner、公开开关旁路均为 `E_CAPABILITY`，检测到写入为 `E_DRY_RUN_WROTE_REPO`。图纸 W-15 的负例仍将 **c4** 绑定到 `E_CAPABILITY`。[DRW-0021.md:723](F:/codist/drawings/DRW-0021.md:723) · [test_worker_contract.py:3483](F:/codist/tests/test_worker_contract.py:3483)

REVIEW: block