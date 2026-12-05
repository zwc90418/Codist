# DRW-0021/T05 教学门收据

教学门已接入 M7 起的收口判定。Teaching 7 项、AC-177 四条独立命令、M6 夹具和指定回归 323 项通过。独立评审启动被拒，任务待评审验收，见 `blocked.md`。

## 命令证据

`py -0p` 显示未登记解释器。以下命令使用同一 Python 3.12.9 解释器。各日志首行保留完整命令，末行记录退出码。Red 的堆栈路径已脱敏。

共有前缀：

```powershell
$env:PYTHONPATH='src'; $env:PYTHONUTF8='1'; $env:PYTHONDONTWRITEBYTECODE='1'; & "$env:LOCALAPPDATA/Programs/Python/Python312/python.exe"
```

| 判据 | 前缀后的完整参数 | 退出码 | 日志 |
| --- | --- | ---: | --- |
| C-01 red | `-m unittest tests.test_worker_contract.Teaching` | 1 | `run/C-01-red.out` |
| C-02 green | `-m unittest tests.test_worker_contract.Teaching` | 0 | `run/C-02-green.out` |
| AC-177/c1 | `-m unittest tests.test_worker_contract.Teaching.test_c1` | 0 | `run/AC-177-c1.out` |
| AC-177/c2 | `-m unittest tests.test_worker_contract.Teaching.test_c2` | 0 | `run/AC-177-c2.out` |
| AC-177/c3 | `-m unittest tests.test_worker_contract.Teaching.test_c3` | 0 | `run/AC-177-c3.out` |
| AC-177/c4 | `-m unittest tests.test_worker_contract.Teaching.test_c4` | 0 | `run/AC-177-c4.out` |
| C-03 历史夹具 | `-m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed` | 0 | `run/C-03-M6.out` |
| 指定回归 | 见下方参数 | 0 | `run/regression.out` |

指定回归参数：

```text
-m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs tests.test_worker_contract.Stage tests.test_worker_contract.Events tests.test_worker_contract.Budget tests.test_worker_contract.Receipt tests.test_worker_contract.Authority tests.test_worker_contract.SelfReview tests.test_worker_contract.Docs tests.test_worker_contract.Channels tests.test_worker_contract.Lifecycle tests.test_worker_contract.Submit tests.test_worker_contract.Activation tests.test_worker_contract.DryRun tests.test_dispatch_events tests.test_skills_inventory tests.test_m6_review
```

## 四条验收与历史边界

| 条目 | 可复核结果 |
| --- | --- |
| AC-177/c1 | Red 证明缺材料时 check 原返回 0。接线后同条件返回 2 和 `E_TEACHING_MISSING`，材料缺增量返回 `E_FIELD_MISSING`。 |
| AC-177/c2 | 拒绝不存在或越界的文档位置以及越界的修改行。零踩坑时复查行存在才放行。 |
| AC-177/c3 | M7 冷启动与 M10 上轮对比通过。后续缺 `previous_*` 或再次申报基线被拒。 |
| AC-177/c4 | 拒绝缺 owner、缺 due、无效 due 和未清条目。显式核销或豁免后通过。 |
| C-03 / M6 | P2 已清夹具输出 L0 1 REQ / 1 AC、L1 1 任务证据 / 1 AC 证据、缺口 0 和内容摘要。 |

`src/codist/teaching.py:52` 负责校验，`src/codist/closure.py:826` 接入收口 findings 和 gaps。`tests/test_worker_contract.py:3788` 在临时根把教学债从 open 写为 closed，check 从 2 转为 0，两次 check 的 evidence 和两种摘要都相同，文件快照自各次 check 前后保持一致。

## 冷启动基线和教学债核销

- `tests/fixtures/worker/teaching/docs/teaching/M7.json:12` 提供测试基线 `RUN10`，撞墙 12 次，`baseline=true`。两条基线接缝测试验证首次省略对比字段与后续缺字段拒绝。
- 同一夹具的 `T-01` 归 `supervisor`，`due=2026-12-31`。`run/AC-177-c4.out` 记录 open、debt、argued 均拒绝，显式 closed 或 waived 后问题数归零。集成验收在临时材料中演练 open → closed，仓库真实材料由督导提交。

独立评审首轮与 `--ephemeral` 重试均退出 1。完整命令和拒绝原因分别见 `run/review-attempt.out`、`run/review-retry.out`。

## r2

保留 `blocked.md` 的 r1 阻塞记录。r2 修复了 `dispatch/C10-M7/DRW-0021/T05/codex-review.md` 所列的四项问题。

- 教学债豁免按收口的 `now` 校验操作员授权和带时区的到期时点。缺豁免、授权无效、时点格式错误或在收口时已到期均报 `E_REVIEW_DEBT_SHAPE`。`check` 和 `confirm` 将完整时点传给教学门。M7 集成测试用同一份材料在同日到期前后分别得到退出码 0 和 2，并校验只读性。
- 后续里程碑使用同一个复跑 ID 会报 `E_FIELD_OUT_OF_RANGE`。不同复跑 ID 且计数均为非负整数时通过。教学债缺 `owner`、`due` 或 `status` 均报 `E_REVIEW_DEBT_SHAPE`。
- 冷启动基线见 `dispatch/C10-M7/RUN10.json`。文件引用 `dispatch/C10-M7/T01/run/18-full-suite.out:113` 的历史结果。`f64c9d1` 共运行 3220 项，结果为 OK，跳过 2 项。`wall_hits=0` 沿用 RUN10 原记录。r1 的 12 次是测试夹具计数。

| 验证 | 结果 | 日志 |
| --- | --- | --- |
| Teaching | 7 项通过，退出 0 | `run/r2-Teaching.out` |
| AC-177/c1–c4 | 四条独立命令均退出 0 | `run/r2-AC-177-c1.out`、`run/r2-AC-177-c2.out`、`run/r2-AC-177-c3.out`、`run/r2-AC-177-c4.out` |
| M6 已清夹具 | 缺口 0，退出 0 | `run/r2-C-03-M6.out` |
| r1 指定回归 | 323 项通过，退出 0 | `run/r2-regression.out` |

STATUS: done
