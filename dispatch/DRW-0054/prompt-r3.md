# DRW-0054 出图第三轮：按评审把三处设计改对（仍 rev1，未注册）

独立评审（`dispatch/DRW-0054/astra-r2.md`）判：**P0 无、P3 无**，但有三项 P1 与一项 P2，全部是**设计/接线**问题，不是文字问题。你的候选 `dispatch/DRW-0054/draft/DRAW-0054.md` 仍是 rev1（**尚未注册**），所以在原地改候选、不要 amend、不要升版号。

## P1-1 T01 的重派在阶段分流处不可达

图纸开头写「仅在原发射点透传目标」，同一张图的步骤又要求 `next=done`、已进入下一里程碑时也能重派——自相矛盾。实际代码：`src/codist/supervisor_wake.py:143` 在 `close` 阶段直接发收口包、其他非 `dispatch` 阶段直接返回；就算进了 `dispatch`，`:146` 比对的也是**普通路由图**，不一定是仍有效的旧图活动 pin。

**改法**：把「显式重派候选」的识别放到**阶段分流之前**——用已验证的活动 pin、`active_contract` 与 `current_task` 判断；识别出来之后仍走原有的在飞、终态、熔断、lease、`judge_redispatch`、收敛守卫。图上要写清：`supervisor_wake` 只负责**替换分流与传参**，判定本身放在有额度的既有模块（例如 `supervisor_judge.py` 的纯函数，别塞进只剩 2 行的 `supervisor_wake`，也别碰 `supervisor_queue`/`supervisor_budget`——它们属 `DRW-0025`）。

两个场景都要有断言：`next=done` 之后与「已进下一里程碑」时，显式目标**只启动一次**；没有匹配的重派请求时，**不得**派出下一里程碑的普通任务。

## P1-2 T02 的「扫描失败零探针、零派工事件」没有调用点

图纸第 445 行附近承诺了这件事，但 `src/codist/worker.py:293` 在 `_prepare` 里**先探通道**，第一次 `_snapshot` 到 `:369` 才扫受保护树；常驻路径这时已经在 `src/codist/supervisor_wake.py:387` 写了 `dispatch.requested/started`。

**改法**：在 `_prepare` 里、`doctor.preflight` 通过之后、**选组与探针之前**插一个受保护树可枚举性检查，并保留执行前后各一次的指纹扫描。用**同一个**不可读的 `dispatch/**/channel-*` 分别验证 CLI 入口与常驻入口：内层返回 `BLOCK_WORKER_DENYLIST` 并带路径，**探针数 0、子进程 0、新增派工事件 0**。不要拿预检的 `E_FIELD_OUT_OF_RANGE` 冒充扫描拒绝码。

## P1-3 机器接线没证明两个新行为

- W-02 止于 `validated_prepare`，没有接到真实的 `worker.prepare` 调用；
- W-03 从 EP-01 起步，而 CLI 走的是 `src/codist/worker.py:415` 的 `_prepare`，**不经过**常驻的 `worker.prepare`；
- W-05 正例用 `fake` 通道，在 `src/codist/channel_adapter.py:281` 就返回，根本没到 `:286` 建 spool；负例的 `E_FIELD_OUT_OF_RANGE` 虽然真，但发生在建目录之前，也没经过扫描。

**改法**：W-01（无绑定包拒绝）、W-02（提示词偏离拒绝）、W-03（参数互斥）、W-04（预检拒绝）保留为各自回归；另外把「包装器 → 注入的 `worker.prepare` → 既有判据」这条边写成 T01 的 C-01 正反例；把 T02 的 C-01 改成**非 fake** 适配器 + 假 runner 的正例并绑到 W-05；扫描负例单列一条并断言原码。**不许只在 `negative_case` 文字里补接线**——`error_code`/`cmd` 必须真的走那条边。

## P2 瞬态目录 vs 持久日志

图纸要求把瞬态目录迁走、保留持久日志，但现有消费者 `tests/test_m10_preflight.py:510` 固定读 `channel-*/stdout.log`，而该测试文件被你声明为只读。

**改法**：明确持久日志的相对路径。二选一并在图上写死：
- **(a) 保留兼容布局**：仓内 `channel-*/` 只存**可枚举的日志**，临时 spool 全部在仓外——这样那条测试不用改；
- **(b) 改成平铺文件**：那就把 `tests/test_m10_preflight.py` 放进 T02 的**精确写集**，并与 `_execute` 的实时 drain 同步。

我建议 (a)：改动面小，且符合「仓内不承载临时 spool」的初衷。

## 不许改的东西

- 范围仍是两个任务、两条 REQ（`REQ-190`/`AC-216`、`REQ-192`/`AC-218`）；8 个 case 名逐字保留；
- 不新增 ARCH 模块、不碰 `supervisor_queue`/`supervisor_budget`、不动 `ledger_*`；
- `prd` 仍钉 rev51 + `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7`；`architecture` 仍钉 ARCH rev56 + `ccdb6250351d35d692faeffae1de8762749ff3ce075d127e412966cf25eaaac2`；
- 行数额度不变：`supervisor_wake` 398/400、`supervisor_preview` 399/400（各 +2 行内）、`worker` 457/657、`channel_adapter` 450/650、`supervisor_judge` 506/706。

## 交付

原地改 `dispatch/DRW-0054/draft/DRAW-0054.md` 与 `dispatch/DRW-0054/draft/DRW-0054.rev1.json`，然后跑：

```
py -X utf8 -m codist.drawing check --stage list dispatch/DRW-0054/draft/DRAW-0054.md
py -X utf8 -m codist.drawing check --stage list --json dispatch/DRW-0054/draft/DRAW-0054.md
```

回执 `dispatch/DRW-0054/report.md`（首行 `STATUS: done`）：逐条写三项 P1 与 P2 怎么改的（改了哪条 wiring / 哪个 step / 哪段写集）、新的 `drawing_hash`、剩余风险。不要再跑评审（我另起），不要写占位（我写）。
