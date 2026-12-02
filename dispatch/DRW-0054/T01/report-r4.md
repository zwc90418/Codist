结论：DRW-0054 / T01 rev1 的 F1–F4 与 K2 时钟补证已实现，九项反向变异均打红；K2 两条既有失败未改，ARCH ratchet 仍阻塞，待独立评审。

## 机制收据

- **F1｜禁止旧派工重复完成。** `src/codist/supervisor_judge.py:344` 按 FLOW 闭集折叠，非法 `to=active` 不参与，保留 `blocked`；`:364` 单独拒绝被本 activation 内的后续 `task.completed` 消费、却恢复为 `active` 的派工。两条都要做：闭集不能拦合法拼写的 `to=current`，完成序检查也不能代替输入闭集。`src/codist/supervisor_wake.py:153` 阻断选择器把同一目标重新派工。
  - `tests/test_m10_dispatch_wiring.py:436` 跑真实 tick：`task.completed`、`dispatch.requested` 均无增量，`terminal_evidence`、`_read`、闸门、`_launch` 均 0 次。删 judge `:364` 的拒绝分支，事件列表多一条 `task.completed`；只删 wake `:153`，`_launch` 从 0 变 1。
  - `tests/test_m10_dispatch_wiring.py:453` 断言 `to=active` 保持 blocked；删 judge `:344` 的 FLOW 分支即红（`active != blocked`）。`:461` 的 `to=completed` 和 `to=reviewing` 都能正常 `accept`，只有一条完成事件。
- **F2｜先报信号，仍拒收回执。** `src/codist/supervisor_wake.py:122` 在 `:123` 的 refusal 之前检查信号。`tests/test_m10_dispatch_wiring.py:474` 构造本地 worker 已 started、接管时 blocked；未决提案、风险 note、无主信封分别唤醒。第二 tick 仍暂停，包不变、不追加 ops 日志，账本不变，`_consume` 0 次。把 `:123` 移回 `:122` 前，三例均从 `wake` 变 `in_flight`；删掉 `:123`，无信号对照的 `_consume` 从 0 变 1。
- **F3｜一 tick 最多接管一个预算槽。** `src/codist/supervisor_wake.py:119` 保留已有槽，`:125` 只接管未占槽的合法在飞孤儿，`:127` 单 tick 标记，后续仍检查信号并尝试结算。`tests/test_m10_dispatch_wiring.py:509` 使用 T01/T02 两条真实 `dispatch.started` 和内存预算持久层；前两 tick 无信封，计数始终为 1，`last_dispatch_id` 保持 T02，熔断次数 0。补回 T01 信封后，T01 仍独立 `complete → reviewing → accept`，不换槽、不再接管。删 `:127`，第二个孤儿尝试接管导致首 tick `wake`；忽略 `:119` 旧槽，`start_run` 从 1 变 2。
- **F4 / K2｜一份评审登记、显式 tick 时间。** `src/codist/submit.py:665` 在调用方已持锁时统一校验并登记；`:689` 和 `src/codist/supervisor_wake.py:305` 同调这一入口，wake 在 `:304` 保留锁内防漂移复核。`tests/test_m10_dispatch_wiring.py:556` 逐字段比较手工入口的 append 参数和 wake 实际落盘事件（`type`、`actor`、`object`、完整 `payload`、事件顶层 `at`），并断言 `at ==` 登记 tick 的时间 `2026-01-02T00:00:03+00:00`。删 wake `:305` 的共用调用，调用数从 2 变 1；只将该行时钟改为 `submit.utc_now_ms()`，`:578` 的精确时间相等断言即红。

开工复现：原实现上 F1 重复完成且折叠非法 `active`，F2 三个信号均错误返回 `in_flight`，F3 duty 两 tick 为 `2 → 4`，F1 合法恢复对照通过；静态核对确认 F4 两处各自校验并组装同一负载。修后反向测试逐次在内存替换单个分支/语句，九项均触发断言失败、无测试运行错误，`mutation harness exit=0`；未把变异写到磁盘。

## 行数

| 文件 | 开工 | `wc -l` | 净变动 | 合同上限 |
|---|---:|---:|---:|---:|
| `src/codist/supervisor_wake.py` | 395 | 390 | **−5** | 400（且净增 ≤ 0） |
| `src/codist/supervisor_judge.py` | 649 | 656 | +7 | 706 |
| `src/codist/submit.py` | 712 | 712 | 0 | 800 |
| `tests/test_m10_dispatch_wiring.py` | 418 | 581 | +163 | 无 |

逐文件 `wc -l` 与 PowerShell `Get-Content` 的行数一致。`src/codist/supervisor_preview.py` 仍为 400 行，本轮未改。

## 离线验证

`$python` 为已安装 Python 3.12.14；`PYTHONPATH` 指向仓库 `src`，`PYTHONTZPATH` 指向本机 Git 的 IANA 时区库。实际测试命令及结果：

```powershell
& $python -B -X utf8 -m unittest tests.test_m10_dispatch_wiring     # exit=0；18/18
& $python -B -X utf8 -m unittest tests.test_supervisor_wake        # exit=1；30 项，1 failure + 1 error，仅 K2
& $python -B -X utf8 -m unittest tests.test_supervisor_judge       # exit=0；5/5
& $python -B -X utf8 -m unittest tests.test_supervisor_budget      # exit=1；15 项，默认临时目录 2 条配置写入失败
& $python -B -X utf8 -m unittest tests.test_submit                 # exit=1；模块不存在
& $python -B -X utf8 -m unittest tests.test_submit_review_report   # exit=0；14/14，实际 submit 套件
& $python -B -X utf8 -m unittest tests.test_supervisor_loop         # exit=0；11/11，常驻循环/重协调
& $python -B -X utf8 -m unittest tests.test_code_bundle            # exit=0；5/5，补查 submit 接缝
```

`ls tests | Select-String resident` 只命中 `tests/test_m10_dispatch_wiring.py`，没有独立的 `resident` 命名套件，另跑了常驻 `test_supervisor_loop`。预算配置失败为 `test_supervisor_section_roundtrip` 和 `test_supervisor_section_roundtrip_and_worker_type_axis`：默认临时目录的 Windows 目录固定操作报 `PermissionError`（`winerror=5`）。按类分组复跑覆盖全部 15 项，均通过；仅配置组使用仓库现有 `run/tmp`，未改测试或生产配置。

```powershell
& $python -B -X utf8 -m unittest tests.test_supervisor_budget.Breaker tests.test_supervisor_budget.DaemonClosedLoop tests.test_supervisor_budget.SoftBudget tests.test_supervisor_budget.SupervisorCli  # exit=0；12/12
$env:TEMP=(Resolve-Path run/tmp).Path; $env:TMP=$env:TEMP
& $python -B -X utf8 -m unittest tests.test_supervisor_budget.Config  # exit=0；3/3
```

整套都改用 `run/tmp` 的额外试跑停在 14 个进度点，已中止，未计为通过；上面的分组复跑均有退出码。

K2 未改的两条：

- `test_legacy_channel_records_effective_timeout`：期望 `dispatch`，实际 `wake`。
- `test_cold_start_does_not_use_local_pid_as_remote_termination`：期望一条 `dispatch.requested`，实际零条。

## 架构与边界

```text
& $python -B -X utf8 -m codist.arch check arch/ARCH-0001.md
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/supervisor_judge.py: src/codist/supervisor_judge.py 从 506 增到 656，无足额增长审批
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/worker.py: src/codist/worker.py 从 457 增到 458，无足额增长审批
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
arch exit=2
```

内存撤销 judge 本轮 7 行后，起点 649 行仍报同一条 ratchet 错，`worker.py` 同样报错；对照退出码也是 2。本轮不能改 ARCH/账本或替代增长审批；请督导另行裁定已注册 ratchet 的额度，再重跑门禁。

未改 A 的 actor 判据、图纸、账本、ARCH、`dispatch/**`、两条 K2 用例或其他通道行为；激活前/启动前 `_breaker_pause`、`channel_deferred`、DSH 终态及 `_remote_pause` 均保留。未暂存或提交。当前沙箱禁网，独立评审未落盘。
