# DRW-0054 / T01 / revision 1 — r8 施工回执

**结论：B、C 和 P2 已按合同修改并验证，待独立复评。** wiring 36 项、judge 5 项全绿；wake 仅两条既有失败。两源文件和 _tick 仍为 706／400／54 行；ARCH 只有两条已知 ratchet 错误。只读评审客户端未能启动，没有评审意见落盘。

## 改动、断言与反向验证

| 项 | 改哪行与断言 | 删改哪里会变红（已实跑内存变异） |
|---|---|---|
| P1／B | `src/codist/supervisor_judge.py:384` 改写 resident 守卫：已验收后仅新 activation 能改状态；skipped 直接 blocked 仍拒绝。`tests/test_m10_dispatch_wiring.py:549` 先经公开 tick 真实验收 X，再分别追加 unblocked、blocked → unblocked、repairing → blocked → unblocked（解封目标均为 reviewing）。每例再次 tick，同一 activation 的 `code:X` 验收计数仍为 1、折叠仍为 accepted；随后新 activation 能进入 active。 | 删 judge 守卫，后两个子例变红：`2 != 1`；直接解封子例仍由既有的“源状态必须 blocked”守卫挡住。换回 r7 守卫，带 repairing 的子例仍红：`2 != 1`。 |
| P1／C | `src/codist/supervisor_wake.py:127` 排除活句柄所持 ID；`src/codist/supervisor_wake.py:131` 把原快路径移到对账后。`tests/test_m10_dispatch_wiring.py:658` 保留两种无活句柄排列，新增 Y 持活句柄的排列：X 退役前正常 `in_flight`，X 被新 activation 淘汰后 `wake → paused`；只发布一包、只记一条带 X 的拒绝，零 `_consume`，第二 tick 不重发，账本与 X 信封不变。另一个既有无活句柄用例 `tests/test_m10_dispatch_wiring.py:752` 仍绿。 | 把 wake 快路径放回折叠前，只有活句柄子例变红：`'in_flight' != 'wake'`。 |
| P2 | `tests/test_m10_dispatch_wiring.py:606` 保留真实评审：第一次合法 blocked → unblocked(to=reviewing) 后确认 resident 为 reviewing；再阻塞并确认 resident 为 blocked，随后解封、验收，仍只完成一次。 | 在 judge 的 blocked 守卫中错误拒绝 reviewing 来源，第二次阻塞断言变红：`'reviewing' != 'blocked'`。 |

## 分支顺序与未变语义

- 已有唤醒包仍优先处理：有句柄仍按原样暂停轮询，无句柄仍请求停止；不重复对账或发包。
- 有活句柄时先对账其他本地在飞 worker；无拒绝时仍按原顺序查该句柄的信号、再轮询。排除的只是句柄所持 dispatch ID；远端、非 worker、resident 未退役项的过滤不变。
- `src/codist/supervisor_wake.py:122` 使预算恢复读只发生在无活句柄时；此时仍先恢复预算再对账，killed、结束归类、预算占位判据不变。有活句柄仍由原轮询处理自己的预算。未合并或压缩其他分支。
- B 的守卫仍在更新 resident 状态之前。skipped 的授权 resumed 行为和 unblocked 的源状态／目的状态校验未变；正常 reviewing → blocked 未被拦下。

## 行数

| 对象 | r7 | r8 | 上限 |
|---|---:|---:|---:|
| `src/codist/supervisor_judge.py` | 706 | 706 | 706 |
| `src/codist/supervisor_wake.py` | 400 | 400 | 400 |
| `src/codist/supervisor_wake.py:116` 的 _tick | 54 | 54 | 54 |
| `tests/test_m10_dispatch_wiring.py` | 999 | 1039 | 无新上限 |

源文件以 PowerShell 行数和 Python 字节拆行复核；_tick 以相邻定义起始行差和 AST 跨度独立复核，结果一致。

## 实跑证据

PowerShell 中系统 `py -0p` 无注册项，本回合将 `py` 别名指向本机 Python 3.12.9，设 `PYTHONPATH=src`，`PYTHONTZPATH` 使用本机 Git 的 IANA 时区库。

```text
py -B -X utf8 -m unittest tests.test_m10_dispatch_wiring
Ran 36 tests in 39.757s — OK（退出码 0）
py -B -X utf8 -m unittest tests.test_supervisor_judge
Ran 5 tests in 1.058s — OK（退出码 0）
py -B -X utf8 -m unittest tests.test_supervisor_wake
Ran 30 tests in 20.019s — FAILED (failures=1, errors=1)（退出码 1）
```

wake 仅 r7 的两条既有失败：

- `test_cold_start_does_not_use_local_pid_as_remote_termination`：`ValueError: not enough values to unpack (expected 1, got 0)`。
- `test_legacy_channel_records_effective_timeout`：`AssertionError: 'wake' != 'dispatch'`。

实际 ARCH 命令：`py -B -X utf8 -m codist.arch check arch/ARCH-0001.md`，退出码 **2**。原文：

```text
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/supervisor_judge.py: src/codist/supervisor_judge.py 从 506 增到 706，无足额增长审批
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/worker.py: src/codist/worker.py 从 457 增到 458，无足额增长审批
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

反向验证用 `py -B -X utf8 -` 从 stdin 在内存逐一替换判据，未改磁盘源码；四个变异均命中预期失败，驱动退出码 0。`git diff --check` 对本轮已跟踪的源文件退出码 0。

## 范围与复评

- 未改 D 计费所有权、重开边界淘汰旧候选、零消费断言顺序、_stray 告警归属及 ratchet 额度。禁写模块、ARCH、图纸、账本均未修改；`dispatch/` 仅新增本回执。未暂存或提交。
- 已尝试 `codex.cmd exec --ephemeral --skip-git-repo-check -m gpt-6.2-astra -c 'model_reasoning_effort="high"' -s read-only -C . -o $out -`。退出码 1，`failed to initialize in-process app-server client: 拒绝访问。 (os error 5)`，临时评审输出 0 字节。需在能启动评审客户端的环境做只读复评。
