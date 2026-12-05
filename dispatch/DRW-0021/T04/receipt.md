# DRW-0021/T04 施工收据

REQ-144 / AC-169 已接线。干跑经三轴和只读标记校验后派发，在临时账本走完 requested → started → ended。工具核对注册时点与受保护目录的内容快照，通过后才接收回报并落盘。

## 命令与退出码

本机 py 启动器返回 No installed Python found。证据命令将 py 设为当前 PowerShell 会话内的 Python 3.12.9 别名，并启用 PYTHONUTF8=1、PYTHONDONTWRITEBYTECODE=1。每个日志首行为完整测试命令。

| 判据 | 命令 | 退出码 | 日志 |
|---|---|---:|---|
| C-01 red | py -m unittest tests.test_worker_contract.DryRun | 1 | run/C-01-red.out |
| C-02 green | py -m unittest tests.test_worker_contract.DryRun | 0 | run/C-02-green.out |
| AC-169/c1 | py -m unittest tests.test_worker_contract.DryRun.test_c1 | 0 | run/AC-169-c1.out |
| AC-169/c2 | py -m unittest tests.test_worker_contract.DryRun.test_c2 | 0 | run/AC-169-c2.out |
| AC-169/c3 | py -m unittest tests.test_worker_contract.DryRun.test_c3 | 0 | run/AC-169-c3.out |
| AC-169/c4 | py -m unittest tests.test_worker_contract.DryRun.test_c4 | 0 | run/AC-169-c4.out |
| AC-169/c5 | py -m unittest tests.test_worker_contract.DryRun.test_c5 | 0 | run/AC-169-c5.out |
| 指定回归 | py -m unittest 加指定的 16 个类或模块，命令见日志首行 | 0 | run/regression.out（316 项） |

C-01 的五条断言均因 EP-05 尚未接线而失败。C-02 的五条验收均通过。独立评审命令在初始化本机客户端时遇到权限拒绝，退出 1，日志见 run/review-attempt.out。

## 回报与快照

c5 在临时根用未注册的 DRW-9910 rev1 走完整成功路径。账本事件只出现在临时账本，仓库侧账本始终为空。无通道配置时按显式只读 runner 执行，另由 c1 覆盖已配置通道上的只读标记传递。

~~~text
record: dispatch/DRW-9910/dry-run.md
drawing_id: DRW-9910
revision: 1
drawing_hash: f024449740535164b0d26e25d7b24f518f41e9cc576552c8a84b8d6287ed4825
at: 2026-11-19T00:00:00+08:00
review: not_applicable
changed=[]
~~~

c5 前后逐文件计算 SHA-256，覆盖 src/、tests/、prd/、arch/、drawings/，差值为 changed=[]。c4 在同一保护范围写入 src/runner-write.py，差值为 changed=['src/runner-write.py']，得到 E_DRY_RUN_WROTE_REPO，且未形成回报文件。完整回报与差值分别见 run/AC-169-c5.out 和 run/AC-169-c4.out。

| 缺口 | 检查来源 | 逐条处置 |
|---|---|---|
| 1. T01 has no declared evidence | 只读夹具 runner 读取任务的 done_when.evidence，发现数组为空 | 保留为待处置缺口。对真实候选图应提议 propose(repair)，由督导补证据命令并复跑。该条仅在临时夹具中触发，收据保留原始回报。 |

## r2

- 干跑复制九个受保护目录中存在的目录及本次 prompt，在临时工作区执行派工。生命周期事件进入独立的临时账本。只有执行后快照、回报和注册检查全部通过，才在真实根写入回报。
- c4 用实际子进程向临时工作区内九个受保护目录写入文件，均被快照捕获。拒绝后临时根已删除，夹具原根逐文件哈希一致且没有回报。实际仓库的只读 Git 状态与 1868 个受保护文件的 SHA-256 在 c4 前后一致。
- W-07 的写权 runner 和 W-15 的公开 `once(dry_run=True)` 都返回能力拒绝码 `E_CAPABILITY`，runner 调用数为零。公开 `once` 直接接收干跑三轴也返回同一码。c4 保留 `E_DRY_RUN_WROTE_REPO` 作为隔离执行后检测到写入的具体原因码。
- 同图同版已有 `drawing.validated` 时返回 `E_DRY_RUN_LATE`，较早的调用方时间也无法生成回报。未注册版本在回报中保留调用方注入的 `at`。
- 空或漏任务的边界和判据，以及只有任务 ID、没有判据的映射，都返回 `E_FIELD_MISSING`。覆盖图纸中两个任务且缺口为空的回报通过。

| 验证 | 结果 | 日志 |
|---|---|---|
| DryRun | 5 项通过 | `run/r2-dry-run.out` |
| AC-169/c1–c5 | 逐项通过 | `run/r2-AC-169-c1.out` 至 `run/r2-AC-169-c5.out` |
| Dispatch events | 39 项通过 | `run/r2-dispatch-events.out` |
| r1 指定回归加 DryRun | 321 项通过 | `run/r2-regression.out` |

## r3

- P1-1 在 runner 前后核对真实根的常规文件字节，排除 `.git/`、`ledger/` 和本图的 `dispatch/DRW-0021/`。绝对路径回归确认新增的 `src/absolute-write.py` 被移除，修改和删除的文件逐字节恢复。真实根或临时工作区检测到写入均拒绝生成回报。
- P1-2 公开 `once` 移除了干跑入参和令牌。三轴直派返回 `E_CAPABILITY`，旧关键字调用返回 `TypeError`。`dry_run.run` 通过私有执行体走完临时账本生命周期。
- P1-3 在真实账本写锁内复查同图同版的 `drawing.validated` 并落盘。回归在获取回报锁前注入注册事件，确认返回 `E_DRY_RUN_LATE` 且原回报字节不变。成功路径验证落盘时另一写者拿不到锁。空账本骨架可重复干跑，空事件段仅在临时副本初始化。
- W-15 的 c4 能力拒绝码为 `E_CAPABILITY`，检测到实际写入时的具体原因码为 `E_DRY_RUN_WROTE_REPO`。

| 验证 | 结果 | 日志 |
|---|---|---|
| DryRun | 7 项通过，退出 0 | `run/r3-dry-run.out` |
| Dispatch events | 39 项通过，退出 0 | `run/r3-dispatch-events.out` |
| r1 指定回归 | 316 项通过，退出 0 | `run/r3-regression.out` |

## 督导豁免（2026-11-20）

r3 复审剩余的 3 条 P1（`ledger/`/空目录写入未检测、并发注册回滚竞态、注册持锁错误码）与 1 条 P2（W-15 c4 两层码）按 operator 2026-11-20 16:57 指令豁免。理由与边界见 [C10-M7 豁免](../WAIVER-T04.md)：OS 级只读隔离属 M8 督导运行时，M7 不继续扩张快照/还原补丁。M8 开工前必须复核。

STATUS: done (waived 3 P1 + 1 P2 by supervisor 2026-11-20)
