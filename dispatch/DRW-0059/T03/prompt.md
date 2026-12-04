# DRW-0059/T03 施工合同（禁止写集口径，无允许写集）

本班职责：按图纸 `drawings/DRW-0059.md` 的 **T03 段**逐条落地。`C-07 … C-11` 是验收命令，`AC-231/c1..c4` 是判据原文。
只做这一段。

前置：`T02` 已受理；`DRW-0059` 已激活 `T03`。开工先跑 `{python} -m codist.next`、`git log -1`、`git status --porcelain`。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
E:\python\python.exe -X utf8 -m unittest <模块>
```

## 1. 写权口径（REQ-161 / AC-187：**只给禁止写集**）

**允许**：除禁止写集之外的任何路径。`declarations` 只用于影响面评审。

**禁止写集（硬）**：`ledger/**`、`arch/**`、`drawings/*.md|*.json`、`reviews/**`、`OWNERS.json`、`.codist/agents.json`、
`docs/plan.milestones.json`、`docs/PROGRESS.md`，以及 `must_not` 点名的
`src/codist/review*.py`、`src/codist/closure*.py`、`src/codist/drawing*.py`、`src/codist/worker.py`、
`src/codist/channel_adapter.py`、`src/codist/process_tree.py`、`src/codist/supervisor_judge.py`、`src/codist/supervisor_loop.py`。

## 2. 交付物（照图纸）

| # | 路径 | 形状 |
|---|---|---|
| D-07 | `src/codist/supervisor_dispatch_wiring.py`（新建） | **service 层**，180～260 行（硬顶 400）：持租约显式重派窄入口、写集必填校验、**锁内八项不变量重验**、既有 `judge_redispatch` / `guard_dispatch` 守卫接入、终端裁决记录服务 |
| D-08 | `src/codist/supervisor.py` | **400 → ≤400（净增 ≤0）**：CLI 暴露窄入口，`_run` 里委托新模块，**不内嵌判定逻辑** |
| D-09 | `src/codist/supervisor_wake.py` | **400 → ≤400（净增 ≤0）**：常驻 `_tick` / `_launch` 消费新窄入口 |
| D-10 | `tests/test_supervisor_dispatch_wiring.py`（新建） | 离线测试，覆盖 AC-231 四条 case |

## 3. 语义（AC-231 原文）

- **c1**：普通 `next` 不指向目标时，持租约督导经窄入口仍精确派一次该任务；**锁内重验全部通过**并透传 `dispatch_target`。`tests.test_supervisor_dispatch_wiring.DispatchWiring.test_daemon_passes_dispatch_target`
- **c2**：子进程观测到的 `TEMP`/`TMP`/`TMPDIR` 与瞬态 spool 均在**仓库根之外**，父进程环境变量不变。`...test_subprocess_temp_outside_repo`
- **c3**：仓内运行期**不可枚举**的临时目录不再导致常驻督导拒派；派工正常通过预检与扫描并启动一次。`...test_unreadable_dispatch_dir_does_not_block`
- **c4**：真实受保护树全部 fail-closed，ops 拒绝记录保留内层码 `BLOCK_WORKER_DENYLIST`。`...test_protected_tree_still_fails_closed`
- 另有 c5 命令判据：`{python} -m codist.supervisor check-config --json` 退出 0，输出 `ok: true` 与 `config_digest`。

`must_not`（照抄）：重派入口必须走既有守卫（`judge_redispatch` / `guard_dispatch`），**不得绕过锁内重验**（账本头、活动图版、现行任务、写集、在飞、冻结、预算与档四）；不新增事件类型、不改队列 schema、不新增任务状态；不改 `review.waived` 与 `closure` 语义；`supervisor.py` 与 `supervisor_wake.py` 全文件净增 ≤0。

## 4. 判据（五条都必须 exit 0）

```powershell
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_dispatch_wiring.DispatchWiring.test_daemon_passes_dispatch_target
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_dispatch_wiring.DispatchWiring.test_subprocess_temp_outside_repo
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_dispatch_wiring.DispatchWiring.test_unreadable_dispatch_dir_does_not_block
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_dispatch_wiring.DispatchWiring.test_protected_tree_still_fails_closed
E:\python\python.exe -X utf8 -m codist.supervisor check-config --json
```

## 5. 反例与变异证据（每条都要能变红）

- 把「锁内八项重验」缩成只验一项 → c1 必须红；
- 把仓外 TEMP 改回仓内 → c2 必须红；
- 把「不可枚举临时目录」重新当成拒派理由 → c3 必须红；
- 把受保护树的 fail-closed 放开 → c4 必须红。

## 6. 纪律

- 不许 git `commit/add/stash`；Git 只读。
- 不许削弱既有断言。
- 行数：新模块 ≤400（建议 180–260）；`supervisor.py`、`supervisor_wake.py` **全文件 ≤400 且净增 ≤0**；`supervisor_judge.py`（706 行锚点）与 `supervisor_loop.py` 不许改。
- 收尾自检：`E:\python\python.exe -X utf8 -m codist.drawing check drawings/DRW-0059.md --stage full --root .` 必须 `pass`；`git diff --check` 必须 0。
- supervisor 八套是**既有红**（26F+2E，与 HEAD 基线同名）；不许让它更红，报告给前后失败名集合。
- 报告写 `dispatch/DRW-0059/T03/report.md`。结尾 `STATUS: done | blocked`。
