# 派工：出图 DRW-0054（M10A repair：常驻督导接上既有重派入口 + 预检/扫描接上真实派工）

你是本班施工 worker。模型 codex `gpt-6.2-sol`，effort high，工作区 `F:\codist`。

## 本班职责

产出 **DRW-0054 的候选正本与候选 JSON**，让 `codist.drawing check --stage list` 全绿，然后交回执。
**只出图**：不实现修复，不改 `src/`、`tests/`、`docs/`、`run/`。

## 为什么范围砍到两个任务（很重要，别扩）

上一版（`dispatch/DRW-0054/blocked.md`）的十二条第 block 门是对的，我按它改了策略：

- **不升 PRD**：跨里程碑追溯（`REQ-149/159/174/178`）整块砍掉，只保留 M10A 自己的 `REQ-190` / `REQ-192`。
  「清单生产者」和「暂停后恢复」进入下一轮（另走一次全量 PRD 评审），**本图不碰**。
- **不新增模块**：上一版要 6 个新模块（`review_bundle_prepare`、`worker_protected`、`terminal_disposition` 等），
  每个都要先升 ARCH。本图全部落在**既有模块**里，不碰 ARCH。
- **不碰 `supervisor_budget`**（它属主是 `DRW-0025`）。pin 与 BOM 诊断本图不做。

## 范围（唯一）

| 任务 | 交付 | 合同 |
|---|---|---|
| T01 | 常驻督导真的把重派目标传给 `worker.prepare`：`worker.run --dispatch-target` 已经存在且会过 `judge_redispatch` 与收敛守卫，缺的只是常驻路径不传它 | `REQ-190` / `AC-216` |
| T02 | 真实派工入口的仓外 TEMP 与受保护扫描：`_protected` 只豁免仓库顶层 `run/`，仓内不可枚举的 `dispatch/**/channel-*` 仍会拒派；残余临时目录的创建侧要迁出仓库 | `REQ-192` / `AC-218` |

`AC-216` 的五个 case 与 `AC-218` 的三个 case 必须**逐字**出现在某个 step 的 `expect` 里（共 8 个名字，不能漏、不能改名）：

```
tests.test_m10_redispatch.Redispatch.test_explicit_redispatch
tests.test_m10_redispatch.Redispatch.test_redispatch_guards
tests.test_m10_redispatch.Redispatch.test_block_no_route
tests.test_m10_redispatch.Redispatch.test_flags_mutually_exclusive
tests.test_m10_redispatch.Redispatch.test_v1_readable_and_unversioned_ninth_code_rejected
tests.test_m10_preflight.Preflight.test_preflight_reports_each_item
tests.test_m10_preflight.Preflight.test_preflight_blocks_channel
tests.test_m10_preflight.Preflight.test_dispatch_injects_external_temp_and_effective_line_limit
```

## 行数硬约束（实测，写进图的预计行数里，别自己审批额度）

- **不许碰**：`ledger_core` 1104/1170、`ledger_shapes` 580/580 满、`supervisor.py` 400/400 满、`supervisor_loop` 400/400 满、`supervisor_wake` 398/400（**只剩 2 行**）。
- 有空间：`supervisor_queue` 367/400、`worker` 457/657（+200 额度）、`channel_adapter` 450/650、`doctor` 1380/1580、`supervisor_judge` 506/706。
- 所以：`_tick` 里只许加 **≤2 行**的钩子（例如调用 `supervisor_queue` 的一个小函数）；判定/组装逻辑放 `supervisor_queue` 或 `worker`；`worker.prepare` 加可选目标参数。

## 命令名（可用；别造新事件类型）

本图**不新增事件类型**，不改图队列 schema。重派请求用既有的重派清单机制（`dispatch/M9/redispatch-list.json` 那份的现行形状），
`--dispatch-target` 与 `--target` 的互斥、`judge_redispatch`、收敛守卫都复用既有实现。

## 硬门清单

1. 每个 `authority_of` 非空、跨任务唯一、且都被某条 wiring 的 `to` 消费；`to` 只能是 `entrypoint:EP-xx` 或本图声明过的 authority。
2. 8/8 个 case 名出现在某步 `expect`；`traces.ac_refs` 覆盖 `AC-216` 与 `AC-218`；`scope.req_refs` 覆盖 `REQ-190` 与 `REQ-192`。
3. wiring 的 `e2e`/`negative` 必须能跑：命令里的方法名要在 `tests/` 里真实存在（上面 8 个都在）。
   新写的用例（本图新增的行为证明）放 `tests/test_m10_dispatch_wiring.py`，在任务 `created` 里声明，测试方法名写进 step 的 `expect`。
4. `prd` 钉 `rev 51` + `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7`；
   `architecture` 钉 `ARCH-0001` rev56 + `ccdb6250351d35d692faeffae1de8762749ff3ce075d127e412966cf25eaaac2`。
5. schema `codist/drawing@7`、`revision` 1、`drawing_id` `DRW-0054`；`intent` 只能 `red`/`green`；`must_not` ≤ 5。
6. 不改层白名单、不加层、不删 ADR；**不新增 ARCH 模块**。
7. 不许把"放宽判据"写进图：不扩 `dispatch/**` 的错误白名单、不关 TLS、不把 `propose_pending` 当成功、缺清单不退回评裸文件。

## 前置与归属

- 目标里程碑 **M10A**（repair 图，`kind: "repair"` 或按校验器要求；任务 `prerequisite` 用 `prd_registered(PRD-0001,51)` + `milestone_confirmed(M10A)`）。
- 上一版候选在 `dispatch/DRW-0054/draft/`，可以复用格式与散文，但**机器块要按本提示书重写**。

## 你不需要做的两件事

1. **不要跑 `scripts/review.py`**：你的沙箱起不了嵌套 codex（会 `os error 5`），自评审由督导另起。
2. **不要写评审占位**：`reviews/DRW-0054.rev1.placeholder.json` 由督导在登记前写；`E_PLACEHOLDER_MISSING` 不要你去解。

## 证据命令

```
py -X utf8 -m codist.drawing check --stage list dispatch/DRW-0054/draft/DRAW-0054.md
py -X utf8 -m codist.drawing check --stage list --json dispatch/DRW-0054/draft/DRAW-0054.md   # findings 为 []
```

回执 `dispatch/DRW-0054/report.md`（首行 `STATUS: done`）：①结论 ②改了哪些文件 ③证据与退出码 ④四个任务改成两个任务后的切分理由 ⑤交给督导的动作清单（要登记的 hash、要记的额度）。若仍有 block 门，写 `blocked.md` 并列清是哪条码、卡在哪个对象。

不要写账本、不要开宿主 Goal。
