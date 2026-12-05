# DRW-0054 / T01 / revision 1 — r6 施工回执

**A–E 已实现，离线回归与删线验证完成；待独立评审，未验收。** `wake` 净增 3 行，`judge` 为 705 行。ARCH 仍只有合同列出的两条增长错误；未分配额度、未升版。

## A–E 实现与反证

| 项 | 改动 | 断言与实测删线反证 |
|---|---|---|
| A 完成归属 | `src/codist/supervisor_judge.py:366` 收集同一图纸引脚和任务 activation 内、在完成前已启动并成功结束的候选；`src/codist/supervisor_judge.py:392` 明示 ID 优先，历史事件只认唯一候选。 | `tests/test_m10_dispatch_wiring.py:470`：C 请求早于完成、启动晚于完成，读证据前拒绝，不登记 `code:C`；删除 `judge:418` 的归属拒绝，断言报 `unbound dispatch reached terminal evidence`。`tests/test_m10_dispatch_wiring.py:486` 验证歧义拒绝与明示 ID；`tests/test_m10_dispatch_wiring.py:456` 验证正常 `ended → completed → reviewing → accept`。 |
| B 解封归属 | `src/codist/supervisor_judge.py:384` 同时检查当前为 `blocked` 与目标状态是否合法。 | `tests/test_m10_dispatch_wiring.py:500`：`repairing`、`skipped`、`skipped → resumed`、`accepted` 都不被假解封改写；`code:A` 仍只验收一次。移除 `judge:384` 的源状态检查，四个子用例均红；真正从 reviewing 阻塞再解封的正例见 `tests/test_m10_dispatch_wiring.py:560`。 |
| C 生命周期与提案 | `src/codist/supervisor_judge.py:401` 判生命周期，`src/codist/supervisor_wake.py:126` 只给未退役项查信号。 | `tests/test_m10_dispatch_wiring.py:647`：已 ended、blocked、未决提案的 B 在 A 在飞时只唤醒一次，零 `_consume`；已 accepted 的 B 不唤醒。把 `wake:126` 改回只查在飞项，前者红；去掉退役过滤，后者红。 |
| D 排空收口 | `src/codist/supervisor_wake.py:130` 用 `begin_run` 接管既有派工，不走新派工计费；`src/codist/supervisor_wake.py:134` 从本 tick 已验证的结束结清预算。 | `tests/test_m10_dispatch_wiring.py:738`：持槽的 B 先消费并结清，值班保持 `draining_to_pause`，真实计费入口拒绝新派工；A 仍消费并走完验收，计费保持 1，离开在飞集后才 `paused`。把 `begin_run` 换回 `start_run`，A 的 `complete` 断言红；删除 `wake:134`，B 首 tick 的预算仍 `running`，断言红。 |
| E 持久结束 | `src/codist/supervisor_judge.py:340` 识别已核证的结束；`src/codist/supervisor_wake.py:122` 在接管前对齐当前所有者预算，`src/codist/supervisor_wake.py:98` 保证所有权及幂等。 | `tests/test_m10_dispatch_wiring.py:765`：启动对账生成的 B `ended` 已在账本、预算仍 `running`；首 tick 结清 B，第二 tick A 仅接管一次、累计计费仍为 1，第三 tick 快照不变。删掉 `wake:122`，B 仍 `running`，断言红。另证 killed 不被覆盖、无信封的 DSH timeout 不结清（`tests/test_m10_dispatch_wiring.py:790`、`tests/test_m10_dispatch_wiring.py:820`）。 |

D/E 的 B 是离线验收替身，只替代其制品验收；`tick`、信封对账、预算状态与值班门禁走真实实现。D 的 A 走真实 `_consume` 和评审收口。测试不直接调用 `_finish_budget`。删线和门禁变更均在 Python 子进程内用 `inspect.getsource` 替换并执行单测，不修改工作树；`py -B -X utf8 -` 两次变异驱动退出 0，表示所有预期变异均检出。

## 分类定义

- `src/codist/supervisor_judge.py:309` 定义 `AttemptPhase`，由 `resident_attempts` 对每个目标的最新 worker 请求判定：`RETIRED`（引脚、边界或 activation 已失效，无 resident run ID，或任务已经离开该处理生命周期）；`PENDING`（当前请求尚无在飞或结束记录）；`IN_FLIGHT`（只按已验证的派工流水仍在飞）；`ENDED`（已离开在飞集，当前生命周期仍未退役，包含对账记录）。
- `wake` 给非退役项查信号，只对 `can_consume` 消费信封、只对 `can_settle` 进入结束处理。任务状态许可和派工进程阶段分开；例如 `ENDED + blocked` 查信号，但不消费、不推进任务。
- 预算另外以当前所有者和核证结束为准，不以 `ENDED` 标签或推测的远端超时代替终止证据。DSH 无信封或 `channel_deferred` 不结清；已经 killed 的预算状态不改成 completed。

## 行数

| 文件 | r5 | r6 | 净增 | 上限 |
|---|---:|---:|---:|---:|
| `src/codist/supervisor_wake.py` | 393 | 396 | +3 | 400 |
| `src/codist/supervisor_judge.py` | 656 | 705 | +49 | 706 |
| `tests/test_m10_dispatch_wiring.py` | 698 | 881 | +183 | 不设新上限 |

## 实跑证据

系统 `py -0p` 无已注册解释器。本回合用 PowerShell `Set-Alias py` 指向已安装的 Python 3.12.14；`PYTHONPATH` 指向本仓 `src`，`PYTHONTZPATH` 指向本机 Git 的 IANA 时区库。下列为实际命令和退出码：

```powershell
py -B -X utf8 -m unittest tests.test_m10_dispatch_wiring  # 0: Ran 30 tests in 35.814s; OK
py -B -X utf8 -m unittest tests.test_supervisor_judge     # 0: Ran 5 tests in 1.097s; OK
py -B -X utf8 -m unittest tests.test_supervisor_wake      # 1: Ran 30 tests in 22.172s; failures=1, errors=1
py -B -X utf8 -m codist.arch check arch/ARCH-0001.md       # 2
$paths = @('src/codist/supervisor_wake.py','src/codist/supervisor_judge.py','tests/test_m10_dispatch_wiring.py')
foreach ($path in $paths) { (Get-Content -LiteralPath $path).Count }  # 0，三值经 Python splitlines 复算一致
git diff --check -- $paths  # 0；检查 Git 跟踪的变更
```

`test_supervisor_wake` 只剩两条合同基线：`test_cold_start_does_not_use_local_pid_as_remote_termination`（`ValueError: not enough values to unpack (expected 1, got 0)`）和 `test_legacy_channel_records_effective_timeout`（`AssertionError: 'wake' != 'dispatch'`）。

ARCH 原文：

```text
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/supervisor_judge.py: src/codist/supervisor_judge.py 从 506 增到 705，无足额增长审批
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/worker.py: src/codist/worker.py 从 457 增到 458，无足额增长审批
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

## 未做与存疑

- `_stray` 告警归属按裁定不改；未动 ARCH、账本、图纸及其他排除文件。本回合未暂存或提交。
- 核对账本 V1：`task.completed` 不接受额外 `dispatch_id`；`_task_event` 的 `dispatch_id` 参数传给账本漂移校验，不写进 payload。生产现有写入走唯一候选路径；明示分支用内存事件验证，真正落盘若要携带 ID 需另外批准契约变更。
- 独立评审未落盘：只读 `codex.cmd exec --skip-git-repo-check -m gpt-6.2-astra -c 'model_reasoning_effort="high"' -s read-only -C . -o $out -` 及 `--ephemeral` 重试都退出 1：`failed to initialize in-process app-server client: 拒绝访问。 (os error 5)`；没有有效评审输出。请在可启动评审客户端的环境复评后再决定是否验收。
