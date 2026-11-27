# C10-M7 · DRW-0021/T04 r3：关闭 once 旁路、真实仓库还原、注册锁

r2 复审仍有 3 条 P1：

## P1-1 真实仓库可能被绝对路径写入

- `dry_run.run` 在 runner 执行前，对**真实根**全部文件（排除 `.git/`、`ledger/`、`dispatch/<本图>/`）做内容快照（路径→bytes）。
- runner 返回后，重新扫描真实根：
  - 新增/修改/删除的文件 → 用快照**还原**（写回原 bytes / 删除新增），然后 `E_DRY_RUN_WROTE_REPO`；
  - 临时副本内的写入仍按原逻辑检测。
- 这样即使 runner 用真实仓库绝对路径写入，真实仓库也会被还原并报错。补测试：runner 用真实根绝对路径写 `src/absolute-write.py`，断言报错且文件不存在、原文件字节不变。

## P1-2 公开 once 不得有干跑令牌

- 从 `dispatch.once` 的公开签名**删除** `dry_run` 参数；看到 `code/drawing/drawing` 三轴且无内部执行上下文时一律 `E_CAPABILITY`。
- 把 `once` 的执行体抽成模块私有 `_execute(..., dry_run: bool)`；`once` 只以 `dry_run=False` 调用它，`dry_run.run` 以 `dry_run=True` 调用它。模块级令牌/可传参数全部删除。
- 补测试：`once(..., dry_run=True)` 现在因签名不接受而 `TypeError` 或显式 `E_CAPABILITY`；`dry_run.run` 正常。

## P1-3 注册检查与回报落盘竞态

- `dry_run.run` 在写真实 `dispatch/<图>/dry-run.md` 前，用**真实根 Ledger 的写锁**（`with Ledger(root).locked():`）重查同 `(id,rev)` 的 `drawing.validated`；存在 → `E_DRY_RUN_LATE`；不存在则在锁内写记录。
- 注册（`drawing.validate`）也持同一账本锁，因此两者串行。补测试：模拟注册在检查后、写前发生（可在锁内注入回调/线程），断言最终拒绝且不覆盖记录。

## P2

- 图纸 W-15 的 c4 绑码在收据里写明：能力拒绝码 `E_CAPABILITY`，具体写入原因码 `E_DRY_RUN_WROTE_REPO`；不必改图纸。

## 验证

```
py -m unittest tests.test_worker_contract.DryRun
py -m unittest tests.test_dispatch_events
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T04/receipt.md` 追加「r3」一节；保留 r1/r2。日志追加到 `run/`。

最后一行 `STATUS: done`。
