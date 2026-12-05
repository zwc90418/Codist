# B2a 报告：`codist.flow_model` / `codist.flow` 最小真实实现

- 轮次：B2a（只改 `src/codist/flow*.py`、`tests/test_flow*.py`、`dispatch/M3/B2a/**`）。
- 时间：2026-11-05（Asia/Shanghai）。
- 结论：**实现落地，B1a 的严格门已解**。

## 1. 结论

`src/codist/flow_model.py` 与 `src/codist/flow.py` 已落成可执行的最小真实实现：
状态闭集、六个非终态出口、依赖门、失败四档、8 个 blocked 码闭集都能被离线复核。
B1a 候选 `DRW-0011.candidate.md` 的 `check --stage list` 从 **exit 2（2 条
`E_AC_UNREACHABLE`）** 变为 **exit 0 / pass**；候选图一字未改。

`--stage full` 仍是 exit 2，但唯一 finding 是 `E_CONFIRMATION_MISSING`（候选按
B1a 约定把 `confirmation` 留给督导签），不再是 AC 可达性问题。

## 2. 实现

| 文件 | 内容 |
|---|---|
| `src/codist/flow_model.py` | 纯领域模型：`STATES` / `TRANSITIONS` / `dead_ends()` / `dependency_gate()` / `TIERS` / `LADDER` / `BLOCKED_CODES` / `ladder_issues()`；无 I/O、无墙钟、无 argparse，表可注入。 |
| `src/codist/flow.py` | CLI：`check --dead-ends [--json]`、`check --ladder [--json]`；exit 0 通过、exit 2 问题或用法错误；不读写账本、不写盘。 |

关键口径：

- **状态**：`pending/current/completed/reviewing/repairing/blocked` 六个非终态 +
  `accepted/skipped` 两个终态；非终态必须有通往另一个状态的出口（自环不算出口），
  终态出边、未知端点、重复状态都报 `E_FLOW_DEAD_END`。
- **依赖门**：只有上游全部 `accepted` 才 `ready`；`skipped` 不算清账；依赖等待保持
  `pending`，永不产生 `blocked`。
- **四档**：档 1–3 不阻塞、不等；档 4 才产生 `blocked`（loop 的档 4 停在 loop 层，
  目标状态 `stopped`，码记 `loop.stopped.reason`）。
- **8 码**：`BLOCK_CONFIRM_REQUIRED`、`BLOCK_AMEND_BUDGET`、`BLOCK_SCOPE_CHANGE`、
  `BLOCK_AUTH_REQUIRED`、`BLOCK_REVIEW_WAIVER`、`BLOCK_REQUIREMENT_CONFLICT`、
  `BLOCK_VERDICT_CONFLICT`、`BLOCK_LEDGER_UNRECOVERABLE`。前 7 个来自
  `FLOW.draft.md` §3.3，第 8 个是 `docs/TODO.md` 记录的 REQ-39 `BLOCK_AMEND_BUDGET`；
  没有自造码。`task.blocked` 不接受 `BLOCK_LEDGER_UNRECOVERABLE`。
- **CLI 只读**：不 import `codist.ledger`，不写盘；`--json` 稳定输出
  `schema/check/ok/issues`，ladder 额外输出 4 档与 8 码。

## 3. 测试

| 命令 | 结果 |
|---|---|
| `py -m unittest tests.test_flow_model tests.test_flow_ladder tests.test_flow_dependency_gate` | **53 tests OK** |
| 全量（当前工作区）`py -m unittest discover -s tests -t .` | 1476 tests，**7 failures**，全部在 `tests.test_entrypoint_reference.ReferenceFixtureCliTest`；见 §3.1 |
| 全量（排除碰撞模块）| **1426 tests OK**（B2a 自跑，临时过滤 `tests.test_entrypoint_reference`） |

测试不只看常量：`dead_ends()` 注入缺出口/自环/未知端点/终态出边；`ladder_issues()`
注入缺码、码外、档 1–3 带码、错误对象、重复档位、坏依赖门；CLI 用坏模型注入验证
exit 2 与 JSON 失败形状；另有子进程在临时目录跑真实 CLI 并断言目录仍为空。

### 3.1 全量 7 条失败：外部注册碰撞，不是 B2a 代码问题

失败信息统一是：

```
E_REVISION_REWRITTEN ... 账本已有 DRW-0011 rev1 但 drawing_hash 不同；同版本不能重写
```

原因：`tests/fixtures/references/*.md` 把 `drawing_id` 固定写成 `DRW-0011` 且用
`--root .` 跑真仓库；督导在 06:51 已注册真实 `DRW-0011` rev1（`drawing.validated`
seq 161，`drawing_hash=ebd3d7c8…`），与 fixture 的 hash 不同，于是触发现有
`E_REVISION_REWRITTEN` 门。该失败与 `flow.py` / `flow_model.py` 无关；过滤该模块后
1426 tests 全绿。

**给督导的修法（二选一，不属 B2a 边界）**：把 `tests/fixtures/references/*.md` 的
`drawing_id` 改成保留 id（如 `DRW-9999`），或让该测试用临时 root 而不是 `--root .`。
改完后全量应恢复全绿。

## 4. B1a 严格门

```
py -m codist.drawing check --stage list dispatch/M3/B1a/DRW-0011.candidate.md --root <仓库根>
pass
exit 0
```

收据：`dispatch/M3/B2a/strict-gate.txt`。

同一候选 `--stage full`：exit 2，唯一 finding `E_CONFIRMATION_MISSING`（符合 B1a
“签名留给督导”的约定）。

## 5. codex 只读评审

- 模型 / 强度：`gpt-6-astra` / `high`，`-s read-only`；任务书
  `dispatch/M3/B2a/codex-task.md`，全文 `dispatch/M3/B2a/codex.md`。
- round 1：P0=0，P1=5，P2=2。P1 全部已修：
  1. `pending → blocked` 出口补上；
  2. `dead_ends()` 现在拒绝终态出边；
  3. `handle_failure()` 档 4 校验码在 8 码闭集内且对象范围正确；
  4. `ladder_issues()` 先检查原始档位唯一且恰为 1..4；
  5. `flow_model.py` 从 415 行压到 372 行（< 图纸 `file_lines: 400`）。
- P2 处置：CLI 已显式经过 `states()` / `ladder()` / `blocked_codes()`；严格门收据
  已落 `strict-gate.txt`；`dispatch` / `note` 子命令未实现，已在 `flow.py` docstring
  明说属 B3，不造占位。
- round 2（`codex.round1.md` 保留 round 1 原文；`codex.md` 为 round 2）：
  **P0=0 / P1=0 / P2=0**，明确写“未发现未处置 P0/P1”。

## 6. 边界与工作区

`git status --short`：

```
 M dispatch/M3/A6b/codex-task.md
 M dispatch/M3/A6b/codex.md
 M dispatch/M3/A6b/report.md
 M docs/PROGRESS.md
 M drawings/REGISTRY.json
 M ledger/current.jsonl
?? dispatch/DRW-0011/
?? dispatch/M3/B1a/
?? dispatch/M3/B2a/
?? drawings/DRW-0011.md
?? drawings/DRW-0011.rev1.json
?? src/codist/flow.py
?? src/codist/flow_model.py
?? tests/test_flow_dependency_gate.py
?? tests/test_flow_ladder.py
?? tests/test_flow_model.py
```

- B2a 只写了 `src/codist/flow*.py`、`tests/test_flow*.py`、`dispatch/M3/B2a/**`；
  没有写 Git、没有写账本。
- `dispatch/M3/A6b/**` 的 3 个 `M` 是 B2a 开始前就存在的并行改动，不是本轮写的。
- `docs/PROGRESS.md`、`drawings/REGISTRY.json`、`ledger/current.jsonl`、
  `drawings/DRW-0011*` 是**督导在 06:51 注册 DRW-0011 的并行写入**（confirmation
  `by:"supervisor"`，`capability_ref=operator…authorize-M3-B1#delegated-sign`），
  不是 B2a 写的；B2a 没有碰这些路径，也不能回滚他人注册。它同时造成了 §3.1 的
  fixture 碰撞。

## 7. 给督导的下一步

1. **先处理 fixture 碰撞**（§3.1）：把 `tests/fixtures/references/*.md` 的
   `drawing_id` 改成保留 id，或让该测试用临时 root；改完复跑全量应回到全绿。
   这不在 B2a 的硬边界内（只许 `tests/test_flow*.py`），B2a 没有动 fixture。
2. B1a 的注册已由督导完成（`drawings/DRW-0011.md` rev1，`drawing.validated`
   seq 161）；B2a 侧的严格门收据见 `strict-gate.txt`。
3. 按路线图继续 B2 的下一片（`dispatch` / `note` 的 B3）：`flow.py` 目前只实现
   `check --dead-ends/--ladder`，`dispatch` / `note` 子命令按图纸归 T03/T04，未造
   占位实现。
4. 若督导要重跑 B2a 的自检：
   `$env:PYTHONPATH='src'; py -m unittest tests.test_flow_model tests.test_flow_ladder tests.test_flow_dependency_gate`
   与 `py -m codist.flow check --dead-ends` / `--ladder`。
