# C10-D4 收口时钟边界修复

修复和指定回归测试已完成。只读自评审被 PowerShell 执行策略拦截，等待督导外层评审。

## 根因与改动

库入口直接用 `datetime.fromisoformat(now).astimezone()` 换算判定日，会把缺少时区的输入解释成本地时刻。`closure.check` 和 `closure.confirm` 现在在评审债门之前统一校验 `now`。缺时区、空串和非法时间均抛出 `ValueError`。合法时钟委托 `arch_impact.verdict_day(now, None)` 得到本地日历日。两个入口的 docstring 和 CLI 帮助已同步。

`run_cases` 只把时钟透传给门禁，未参与日期换算，因此本轮保留原实现。

## 证据

| 收据 | 结果 |
| --- | --- |
| `01-baseline-tests.out` | 改前指定三模块 60 项通过，退出 0。 |
| `02-closure-clock-tests.out` | 新增 6 项通过，退出 0。合法偏移收口只追加一条事件，`Z` 格式可用。 |
| `03-targeted-after.out` | 改后同三模块 60 项通过，退出 0。 |
| `04-cli-naive.out` | M7 无时区输入报 `E_USAGE`，退出 3。 |
| `05-cli-aware.out` | 带偏移的输入进入 M7 判据。DRW-0020 证据会调用范围外测试，探针拦截了证据子进程。受限运行因证据缺口退出 2。 |
| `06-lib-repro.out` | 临时根上的两个库入口均抛出 `ValueError`，事件数分别保持 0，复现脚本退出 0。 |
| `07-git-diff.out` | 保存只读差异。`git diff --check` 退出 0。 |
| `08-review-attempt.out` | PowerShell 拒绝加载 `codex.ps1`，评审进程未启动。 |

## 差异范围

```text
$ git diff --stat
 src/codist/closure.py | 24 ++++++++++++++++++++----
 1 file changed, 20 insertions(+), 4 deletions(-)
```

新增测试文件 `tests/test_closure_clock.py` 未暂存，58 行，由收据中的 `git diff --no-index` 单独列出。

## 未决项

请督导按 `blocked.md` 从外层运行只读评审，生成 `codex-r1.md`。M7 CLI 记录仅覆盖受限探针，仓库级收口判定待执行完整证据后方可确认。

卡点为 PowerShell 执行策略拒绝加载 `codex.ps1`，尚无评审结论。

## r2：压回棘轮基线

`src/codist/closure.py` 从 r1 的 1222 行压回 1208 行。棘轮基线对照为 1208 → 1208。`check` 和 `confirm` 直接调用 `arch_impact.verdict_day(now, None)`，仍先校验时钟再判评审债门。

| 收据（`run/`） | 结果 |
| --- | --- |
| `10-linecount.out` | `len(text.splitlines())` 为 1208。 |
| `11-arch-check.out` | `arch check` 退出 0，增长门禁通过。输出含既有的 5 条审批警告和 1 条预算未校准警告。 |
| `12-m5-gates.out` | `tests.test_m5_gates` 5 项通过。 |
| `13-closure-tests.out` | 闭包相关 4 个模块共 66 项通过。 |
| `14-cli-naive.out` | M7 的无时区 `--now` 报 `E_USAGE`，退出 3。 |
| `15-diff.out` | Git 跟踪文件中仅 `src/codist/closure.py` 有改动，`git diff --check` 通过。完整状态保留了开工前已有的未跟踪项。 |

自评审受 PowerShell 执行策略阻塞，原诊断见 `blocked.md` 和 `run/08-review-attempt.out`。本轮评审由督导外层发起，`done` 标记本轮修改和指定验证已交付。

## r3：恢复类型校验 + 行数仍 1208

`check` 和 `confirm` 在日期解析和评审债门之前校验 `now` 的类型。带时区的 `datetime` 和整数 `0` 均抛出 `ValueError`。两个入口的回归测试均验证异常、门禁调用次数为零及账本事件数不变。

| 收据（`run/`） | 结果 |
| --- | --- |
| `17-linecount.out` | `splitlines()` 精确计得 1208 行。 |
| `18-arch-check.out` | 架构检查退出 0，无 `E_ARCH_RATCHET_GROWTH`。输出含既有的 5 条审批警告和 1 条预算警告。 |
| `19-m5-gates.out` | 5 项通过。 |
| `20-closure-tests.out` | 66 项通过。 |
| `21-cli-naive.out` | M7 的无时区 `--now` 报 `E_USAGE`，退出 3。 |
| `22-type-guard.out` | 两个入口的四次探针调用均抛出 `ValueError`，门禁调用与账本事件数均为零。 |
| `23-diff.out` | `git diff --check` 通过。已跟踪改动为 `src/codist/closure.py`，`tests/test_closure_clock.py` 开工时已是未跟踪文件，完整状态记录了其余既有未跟踪项。 |

STATUS: done
