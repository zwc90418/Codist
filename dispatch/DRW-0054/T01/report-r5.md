# DRW-0054 / T01 · revision 1 · r5

**结论：F1′、F2′、F3′、P2-2 已修复并通过离线回归；待独立评审，不作验收结论。** 施工套件 24/24，judge 5/5；wake 仅有合同列明的两条既有失败。ARCH 仍有两条既知 ratchet 错误。P2-1 按裁定不做。

## 修复与反证

- **F1′ a｜第二份请求能走完评审。** `src/codist/supervisor_judge.py:351` 为每个 activation 记录最后一次完成序，`:349` 的重置未改。`tests/test_m10_dispatch_wiring.py:456` 用同一 activation 中 `A 请求 < A 完成 < B 请求 < B 完成` 的已验证账本，断言 B `reviewing → accept`，接受事件绑定 `code:<B>`。把 `:351` 换回 `setdefault`，第一步返回 `None` 而不是 `reviewing`。夹具只在准备历史 B 时绕开今天的两道派工门禁；待测 tick 使用真实绑定、结算及假评审产物。
- **F1′ b｜第二次完成也不可重放。** `src/codist/supervisor_judge.py:364` 与 `src/codist/supervisor_wake.py:156` 在 B 完成后再次 `blocked → current` 时阻止结算和重派。`tests/test_m10_dispatch_wiring.py:469` 断言 `task.completed` 和请求零增量，`terminal_evidence`、`_read`、闸门与 `_launch` 均零调用。换回首次完成序会实际追加第三条 `task.completed`；单删 wake `:156` 则 `_launch` 调用一次。
- **F1′ c｜迟到请求不可冒领。** `tests/test_m10_dispatch_wiring.py:388` 断言 C 晚于 B 完成、任务为 `completed`，仍被拒绝且 `_settle` 未调用、无 `task.accepted`。删 `src/codist/supervisor_judge.py:368` 的分支，C 的拒绝理由变为 `None`，断言变红。
- **F2′ a｜退役提案不拦新 revision。** `src/codist/supervisor_wake.py:124` 只对 `in_flight` 派工查信号；`:125` 保持 `_stray` 的独立判断。`tests/test_m10_dispatch_wiring.py:559` 在已接受的 rev1/T01 留下未决提案，rev2/T02 在飞无信封。tick 只查 T02、接管 T02 并返回 `in_flight`，不产生唤醒包。把 `:124` 换回 `refusal or in_flight`，返回 `wake`。
- **F2′ b｜被拒但仍在飞的孤儿照常唤醒。** `tests/test_m10_dispatch_wiring.py:510` 覆盖 blocked 的未决提案、风险 note、无主信封和无信号对照；`_consume` 始终零调用，`task.completed/accepted` 始终零条。给 `src/codist/supervisor_wake.py:124` 加上 `not attempt.refusal`，提案和风险 note 两例都从 `wake` 变 `in_flight`。
- **F3′ a｜终态释放槽位。** `src/codist/supervisor_wake.py:121` 以 `is_active` 判占槽。`tests/test_m10_dispatch_wiring.py:630` 和 `tests/test_m10_dispatch_wiring.py:633` 分别让 B 真正 `complete_run` 或 `confirm_killed`，下一 tick 只接管 A 一次，再一 tick 仍是 A/running、计数 2、无熔断。只检查记录非空时，槽停在 B/completed 或 B/killed。
- **F3′ b｜同 tick 至多接管一个。** `src/codist/supervisor_wake.py:130` 保留认领标记。`tests/test_m10_dispatch_wiring.py:611` 的双孤儿对照中，两 tick 均 `in_flight`，累计只记 1 次、无熔断，非所有者仍可走 `complete → reviewing → accept`。单删 `:130`，首 tick 变 `wake`。
- **P2-2｜最后一条在飞记录结算后才排空。** `src/codist/supervisor_wake.py:101` 在 draining 时读取收口后的已验证账本，确认无任何剩余在飞，才结束 draining。`tests/test_m10_dispatch_wiring.py:654` 断言 A 先收口后 B/running、duty 为 `draining_to_pause`、简报 `in_flight_draining=True`；B 收口才改为 `paused` 和 `False`。删 `:101` 的在飞检查，A 收口便提前 `paused`。

反向验证用 `& $python -B -X utf8 -` 从标准输入运行，每次只在内存替换上述一处分支或赋值。退出码 0：8 个变异触发 11 条预期断言失败，0 个测试运行错误；未将变异写盘。

## 行数

`wc -l` 与 PowerShell `Get-Content` 分别实测，结果一致。

| 文件 | 开工 | r5 | 净变动 | 上限 |
|---|---:|---:|---:|---:|
| `src/codist/supervisor_wake.py` | 390 | 393 | +3 | 400 |
| `src/codist/supervisor_judge.py` | 656 | 656 | 0 | 706 |
| `tests/test_m10_dispatch_wiring.py` | 581 | 698 | +117 | 无 |

## 实跑命令与输出

系统 `py -0p` 报 `No installed Pythons found!`。本次用 `Set-Alias py $python`，把该 PowerShell 进程的 `py` 指到本机已有的 Python 3.12.14；`PYTHONPATH` 指向本仓 `src`，`PYTHONTZPATH` 指向本机 Git 的 IANA 时区库，`PYTHONDONTWRITEBYTECODE=1`。

```powershell
py -B -X utf8 -m unittest tests.test_m10_dispatch_wiring # exit=0
py -B -X utf8 -m unittest tests.test_supervisor_wake     # exit=1
py -B -X utf8 -m unittest tests.test_supervisor_judge    # exit=0
py -X utf8 -m codist.arch check arch/ARCH-0001.md        # exit=2
$paths=@('src/codist/supervisor_wake.py','src/codist/supervisor_judge.py','tests/test_m10_dispatch_wiring.py')
foreach ($path in $paths) { '{0} {1}' -f (Get-Content $path).Count,$path } # exit=0
git diff --check -- $paths                              # exit=0
```

- `test_m10_dispatch_wiring`：`Ran 24 tests in 19.614s`，`OK`。
- `test_supervisor_wake`：`Ran 30 tests in 18.767s`，`FAILED (failures=1, errors=1)`。仅 `test_legacy_channel_records_effective_timeout`（`'wake' != 'dispatch'`）和 `test_cold_start_does_not_use_local_pid_as_remote_termination`（无 `dispatch.requested`，解包报 `ValueError`）。
- `test_supervisor_judge`：`Ran 5 tests in 1.608s`，`OK`。
- `arch check` 实际输出（两个错误，另有一个非阻断警告）：

```text
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/supervisor_judge.py: src/codist/supervisor_judge.py 从 506 增到 656，无足额增长审批
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/worker.py: src/codist/worker.py 从 457 增到 458，无足额增长审批
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

## 未做与存疑

- **P2-1 不做。** 属既有读侧 FLOW 缺口，已由操作员记入 `docs/M10-BACKLOG.md`，待 PRD 轮后修图。未改 `plan_model.py`、`supervisor_adhoc.py`、`ledger_view.py`、`supervisor_converge.py`，也未动 `submit.py`、`supervisor_budget.py`、ARCH、图纸与账本。两条额度错误按合同顺延，未发 `ratchet.allocated`。
- **独立评审未落盘。** 以 `codex.cmd exec --skip-git-repo-check -m gpt-6.2-astra -c 'model_reasoning_effort="high"' -s read-only -C . -o $out -` 发起只读评审，再加 `--ephemeral` 重试；两次退出码均为 1，`failed to initialize in-process app-server client: 拒绝访问。 (os error 5)`，无有效评审输出。需在允许初始化评审客户端的环境复评；离线证据不替代评审。沙箱的 `.git` 只读，未暂存或提交。
