r2 的公开派发旁路已修复，注册复查与回报替换也已共用真实账本锁。**仍有 3 条 P1 阻塞 AC-169。**

- **P1 · c4，真实仓库仍可留下写入。** 真实根快照跳过 `.git/`、`ledger/` 和本图的派工目录，也只记录常规文件。runner 在真实 `ledger/` 新增普通文件，或在真实 `src/` 新建空目录，都不会触发 `E_DRY_RUN_WROTE_REPO`，有效回报仍可被接受。r3 测试确实使用真实根绝对路径，验证了纳入快照的文件新增被撤销、修改和删除被逐字节恢复。[dry_run.py:79](F:/codist/src/codist/dry_run.py:79) · [test_worker_contract.py:3525](F:/codist/tests/test_worker_contract.py:3525)
- **P1 · c3/c4，干跑会撤销并发注册的合法写入。** 若注册在 runner 执行期间完成，注册器会追加 `drawing.validated` 并写图纸产物。干跑随后把新增产物当作 runner 写入删除，却保留被排除在快照外的账本事件，最终报 `E_DRY_RUN_WROTE_REPO`。r3 竞态测试在回滚结束后才注入注册，未覆盖此顺序。[dry_run.py:273](F:/codist/src/codist/dry_run.py:273) · [drawing.py:495](F:/codist/src/codist/drawing.py:495) · [test_worker_contract.py:3475](F:/codist/tests/test_worker_contract.py:3475)
- **P1 · c3，注册先持锁时错误码不符。** 注册已释放锁时，最终复查会返回 `E_DRY_RUN_LATE` 并保留旧回报。若注册已追加事件且仍持锁，干跑取锁会直接抛 `LedgerBusy`，到不了复查。测试先释放注册锁再让干跑取锁，只证明了前一种顺序。[dry_run.py:288](F:/codist/src/codist/dry_run.py:288) · [ledger_store.py:458](F:/codist/src/codist/ledger_store.py:458) · [test_worker_contract.py:3478](F:/codist/tests/test_worker_contract.py:3478)

公开 `once` 已移除干跑参数和令牌，三轴直派返回 `E_CAPABILITY`，runner 调用数为 0。成功路径经私有 `_execute` 使用临时副本和独立账本，回报写入真实根。r3 最后一轮日志记录 7、39、316 项通过，本次仅作只读核对。[dispatch.py:598](F:/codist/src/codist/dispatch.py:598) · [dry_run.py:270](F:/codist/src/codist/dry_run.py:270) · [test_worker_contract.py:3429](F:/codist/tests/test_worker_contract.py:3429) · [receipt.md:66](F:/codist/dispatch/DRW-0021/T04/receipt.md:66)

REVIEW: block