# DRW-0054 / T01 / revision 1 — r7 施工回执

**B、C、E 和可选 A 已实现并通过本轮离线回归；独立评审未落盘，未验收。** 两个文件均未超行限。ARCH 仍报原有两项 ratchet 增长错误，未改门禁。

## 实现、断言与删线反证

| 项 | 改动与正反例 | 内存删线反证 |
|---|---|---|
| B | `src/codist/supervisor_judge.py:384` 拒绝从终态进入 `blocked`。`tests/test_m10_dispatch_wiring.py:518` 用真实 `_advance` 验证同一 activation 内直接解封、先阻塞再解封两种排列，均只为同一 `code:<dispatch_id>` 验收一次；也覆盖 `skipped`。`tests/test_m10_dispatch_wiring.py:581` 的合法 `reviewing → blocked → unblocked` 仍可验收。 | 删 `judge:384`，`accepted` 和 `skipped` 的插入阻塞子例均报 `SupervisorLoopError not raised`。 |
| C | `src/codist/supervisor_wake.py:126` 用完整在飞集合对账；当前 activation 淘汰 X、或新请求覆盖仍在飞的 X 时，给本地 worker 一次 `WAKE_INVALID`。`tests/test_m10_dispatch_wiring.py:629` 验证包与 ops 包含 ID、target 和原因，第二 tick 不写包、不追加 ops，对 X 零 `_consume`，信封与账本不变。`tests/test_m10_dispatch_wiring.py:712` 的已验收退役提案仍不唤醒。 | 跳过 `wake:127` 的在飞对账循环，两种排列均从预期 `wake` 退回 `in_flight`。 |
| E | `src/codist/supervisor_judge.py:340` 返回预算结束类型 `completed`、`killed` 或未确认；`src/codist/supervisor_wake.py:98` 和 `src/codist/supervisor_wake.py:124` 分开判定 run 收口和值班排空。`tests/test_m10_dispatch_wiring.py:855` 验证本地 `ended(killed)` 恢复只走 `confirm_killed`；`tests/test_m10_dispatch_wiring.py:858` 验证预算已经 killed、最后在飞由 `reconciled` 清除时，duty 只排空一次且 run 保持 killed。`tests/test_m10_dispatch_wiring.py:830` 普通成功、`tests/test_m10_dispatch_wiring.py:896` 待确认 kill、`tests/test_m10_dispatch_wiring.py:908` 无信封 DSH 仍绿。 | 抹平 `judge:348` 的 killed 分支，恢复预算错误变为 `completed`；删 `wake:124` 的已 killed 条件，另一用例的 duty 仍为 `draining_to_pause`。 |
| A | `src/codist/supervisor_judge.py:371` 只把 `returned` 且 `exit_code == 0` 的兼容终态列为成功候选。`tests/test_m10_dispatch_wiring.py:500` 验证旧 `returned/1` 不妨碍新 `ready_to_accept/0` 结算，两个零码候选仍拒绝歧义。 | 删 `judge:371` 的零码条件，`returned/1` 子例的 `can_settle` 变回 `False`。 |

## 腾行说明

- `src/codist/supervisor_judge.py:365` 把关闭／重开边界的条件和赋值合成一行；触发事件、写入键与序号均不变。
- `src/codist/supervisor_wake.py:247` 合并正常运行时的本地 kill 分支；仍先记 `ended`、检查 duty 排空，再确认 killed 并请求停止。超时回收与 DSH 分支语义不变。停滞回收去掉显式 `clear_wake=True`，仍使用预算 API 的同一默认值。
- `src/codist/supervisor_wake.py:266` 内联 `_consume` 的 `target`，仅在已有 `record_ended` 动作时用原目标追加；读证据、选动作与写入顺序不变。
- `src/codist/supervisor_wake.py:271` 内联 `_terminal` 的 `envelope_path` 判断；有路径仍传 `[path]`，无路径仍走默认 ops 证据，触发条件不变。

## 行数

| 文件 | r6 | r7 | 净增 | 上限 |
|---|---:|---:|---:|---:|
| `src/codist/supervisor_wake.py` | 396 | 400 | +4 | 400 |
| `src/codist/supervisor_judge.py` | 705 | 706 | +1 | 706 |
| `tests/test_m10_dispatch_wiring.py` | 881 | 999 | +118 | 无新上限 |

## 实跑证据

系统 `py -0p` 没有已注册解释器。用 PowerShell `Set-Alias py` 指向已安装的 Python 3.12.14；`PYTHONPATH=src`，`PYTHONTZPATH` 指向本机 Git 的 IANA 时区库。最终证据：

```powershell
py -B -X utf8 -m unittest tests.test_m10_dispatch_wiring  # 0: Ran 35 tests in 58.297s; OK
py -B -X utf8 -m unittest tests.test_supervisor_judge     # 0: Ran 5 tests in 0.894s; OK
py -B -X utf8 -m unittest tests.test_supervisor_wake      # 1: Ran 30 tests in 28.597s; FAILED (failures=1, errors=1)
py -B -X utf8 -m codist.arch check arch/ARCH-0001.md        # 2
$paths = @("src/codist/supervisor_wake.py", "src/codist/supervisor_judge.py", "tests/test_m10_dispatch_wiring.py")
foreach ($file in $paths) { "$file $((Get-Content -LiteralPath $file).Count)" }  # 成功
py -B -X utf8 -c 'from pathlib import Path; import sys; print([(p,len(Path(p).read_bytes().splitlines()),len(Path(p).read_bytes().splitlines())-b) for p,b in zip(sys.argv[1:],(396,705,881),strict=True)])' @paths  # 0; 行数与 Get-Content 一致
git diff --check -- @paths  # 0（已跟踪文件）
py -B -X utf8 -  # 0; stdin 内存变异驱动，B / C / E 类型 / E duty / A 五个变异均被检出
```

`test_supervisor_wake` 仅合同列明的既有两条：`test_cold_start_does_not_use_local_pid_as_remote_termination` 为 `ValueError: not enough values to unpack (expected 1, got 0)`；`test_legacy_channel_records_effective_timeout` 为 `AssertionError: 'wake' != 'dispatch'`。

ARCH 原文：

```text
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/supervisor_judge.py: src/codist/supervisor_judge.py 从 506 增到 706，无足额增长审批
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/worker.py: src/codist/worker.py 从 457 增到 458，无足额增长审批
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

## 出界项与存疑

- 未改 D 计费所有权、重开边界对旧候选的处理、零消费断言的顺序性、`_stray` 告警归属。不改 ARCH、图纸、账本和其他禁写文件；`dispatch/` 只新增本回执。未暂存、未提交。
- 已用 `codex.cmd exec --ephemeral --skip-git-repo-check -m gpt-6.2-astra -c 'model_reasoning_effort="high"' -s read-only -C . -o $out -` 尝试独立评审，退出 1：`failed to initialize in-process app-server client: 拒绝访问。 (os error 5)`。临时输出为 0 字节，无评审意见。下一步是在可启动评审客户端的环境，只读复评本轮补丁。
