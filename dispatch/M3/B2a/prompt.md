# B2a 派工：`codist.flow` / `flow_model` 最小真实实现（解 B1a 严格门）

## 0 背景

B1a 的 `DRW-0011` 候选已写好，但 `drawing check --stage list` 只因 2 条
`E_AC_UNREACHABLE`（AC-10/AC-12 的 `-m codist.flow` 解析不到 `src/codist/flow.py`）失败。
按 B1a 报告的选项 A，先做 B2a：落 `flow_model` / `flow` 的最小真实实现，再注册 B1a。

## 1 硬边界

- 不写 Git；不写账本；不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`。
- 只改 `src/codist/flow*.py`、`tests/test_flow*.py`、`dispatch/M3/B2a/**`。
- 不放宽检查；不删 AC；不伪造 run。

## 2 需求依据

- `prd/PRD-0001.md` rev17：REQ-06（六非终态/合法出口/依赖门槛）、REQ-07（失败四档/8 个 blocked 码）、AC-10（`{python} -m codist.flow check --dead-ends`）、AC-12（`{python} -m codist.flow check --ladder`）。
- `dispatch/M3/B1a/DRW-0011.candidate.md` 的 `architecture.modules`/entrypoints（只读）——模块 id 用 `flow_model`/`flow`，入口用 `check --dead-ends` / `check --ladder`。
- `arch/ARCH-0001.md` rev3：`flow_model`(domain)、`flow`(cli)。

## 3 实现

### `src/codist/flow_model.py`
- 状态闭集：六个非终态 + `accepted`/`skipped` 两个终态；每个非终态至少一条合法出口（`dead_ends()` 返回空才绿）。
- 依赖门槛：上游未 `accepted` 时下游保持 `pending`，不产生 `blocked`（`ladder` 判据可覆盖）。
- 失败四档：1 重试换道、2 声明默认值、3 降级加通知、4 阻塞；只有第 4 档产生 `blocked`。
- `BLOCKED_CODES`：8 个闭集码（从 PRD REQ-07/现有文档取；不得自造码）；`ladder_issues()` 返回不在闭集/档位错配的问题。
- 纯函数、无 I/O、无墙钟；输入可注入。

### `src/codist/flow.py`
- `{python} -m codist.flow check --dead-ends [--json]`：无死路 exit 0，有死路 exit 2 并给码/详情。
- `{python} -m codist.flow check --ladder [--json]`：档位/码闭集/依赖门槛一致 exit 0，否则 exit 2。
- 用法/退出码写清；不读写账本、不写盘。

### 测试
- `tests/test_flow_model.py`：状态闭集、每个非终态出口、死路反例、依赖门槛、四档与 8 码闭集。
- `tests/test_flow_ladder.py`：CLI 两个子命令的 exit 0/2、`--json` 形状、无副作用。
- 跑 `py -m unittest tests.test_flow_model tests.test_flow_ladder` 与全量。

## 4 解 B1a 严格门

- 实现后跑：
  `py -m codist.drawing check --stage list dispatch/M3/B1a/DRW-0011.candidate.md --root <仓库根>`
  期望 **exit 0 / pass**；若仍有 `E_AC_UNREACHABLE`，按实际报给督导，不要改候选图。
- 记录 `git status`；不得有 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、账本改动。

## 5 codex review

写 `dispatch/M3/B2a/codex-task.md`，用：

```powershell
Get-Content dispatch/M3/B2a/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/B2a/codex.md -
```

模型 `gpt-6-astra`、强度 `high`。只读评审：状态闭集/出口、四档与 8 码、依赖门槛、CLI 退出码、是否真能解 AC-10/AC-12、测试是否假绿。改到无 P0/P1。

## 6 报告

`dispatch/M3/B2a/report.md`：结论、实现/测试、B1a strict 结果、codex P0/P1/P2、`git status`、给督导的下一步。
