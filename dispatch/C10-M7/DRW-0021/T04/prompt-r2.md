# C10-M7 · DRW-0021/T04 r2：修 astra 的 4 条 P1 与 1 条 P2

只改 `src/codist/dry_run.py`、`src/codist/dispatch.py`、`tests/test_worker_contract.py` 的 `DryRun` 与本任务夹具；不改图纸/ARCH/根账本，不写 Git。先读 `codex-review.md`。

## P1-1 只读必须落实到执行进程

- `dry_run.run` 不在真实仓库目录执行 runner：把本次干跑需要的树复制到临时目录（至少 `src/`、`tests/`、`prd/`、`arch/`、`drawings/`、`worker/`、`reviews/`、`ledger/`、`prompts/` 中存在的部分），在临时根执行 `dispatch.once`/runner。
- 执行前后对临时根做内容快照；runner 写入任何受保护目录 → `E_DRY_RUN_WROTE_REPO`，删除临时根，**真实仓库零变化**。
- 成功后才把 `dispatch/<图>/dry-run.md` 写到真实根。c4 断言：真实仓库 `git status`/文件哈希不变，临时写入不残留。
- `Runner.readonly` 仍必须 True；带写权 → `E_CAPABILITY`（W-07 口径）。

## P1-2 公开 once 不得绕过干跑检查

- 去掉 `dispatch.once` 的公开 `dry_run=True` 旁路：`once` 看到 dry-run 轴（`code/drawing/drawing`）且没有内部令牌时 → `E_CAPABILITY`，提示走 `codist.dry_run`。
- `dry_run.run` 通过模块私有入口（如 `dispatch._once_dry` 或私有 sentinel）调用同一执行路径；外部直接 `once(dry_run=True)` 不再能执行 runner。
- 补测试：直接 `once(dry_run=True)` → `E_CAPABILITY`，runner 0 次；`dry_run.run` 正常。

## P1-3 已注册版本不得事后补写

- 只要同 `(drawing_id, revision)` 存在 `drawing.validated`，`dry_run.run` 一律拒 `E_DRY_RUN_LATE`，**不比较调用方 at**（早 at 也不能补写）。
- 未注册图纸允许，记录 `at` 用调用方注入值。
- 补测试：先注册再传更早 at → 拒，真实仓库无记录。

## P1-4 空边界/空判据不得接收

- `task_boundaries` 必须覆盖图纸机器块里的全部任务 id（至少每个任务一项）；`criteria_map` 必须为每个任务至少给出一条 AC/判据映射；否则 `E_FIELD_MISSING`。
- 缺口可以真实为空，但边界/判据不能空。
- 补测试：runner 返回两个空数组 → 拒；覆盖全部任务 → 通过。

## P2 错误码口径

- W-07 写权 runner → `E_CAPABILITY`；W-15 公开 once 旁路 → `E_CAPABILITY`；W-06 已在 T03。
- c2 断言改为 `E_CAPABILITY`；c4 保留 `E_DRY_RUN_WROTE_REPO` 并在收据写明它是具体原因码、能力拒绝码为 `E_CAPABILITY`。

## 验证

```
py -m unittest tests.test_worker_contract.DryRun
py -m unittest tests.test_worker_contract.DryRun.test_c1   # … c5
py -m unittest tests.test_dispatch_events
```

指定回归同 r1（含 DryRun）。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T04/receipt.md` 追加「r2」一节：临时根隔离、真实仓库零变化、once 旁路关闭、注册后拒、空边界拒、错误码。保留 r1。日志追加到 `run/`。

最后一行 `STATUS: done`。
