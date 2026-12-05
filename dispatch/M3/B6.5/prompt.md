# B6.5 派工：派工事件 → 冻结门的契约修复（codex B6 P1-1）

你在 `F:\codist`（Windows，Python 3.12，`$env:PYTHONPATH='F:\codist\src'`）。你是被派工的施工会话：
**不写 Git、不写真账本、不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`**。
只改 `src/codist/drawing.py`（必要时 `src/codist/dispatch.py` 的消费面）、`tests/**`、`dispatch/M3/B6.5/**`。

## 事实（codex B6 复核，`dispatch/M3/B6/codex.md`）

`drawing.py:1055` 附近的“已受理任务冻结”检查读 `payload.task_id`；而 B3 的真实派工事件是
`dispatch.requested` / `dispatch.ended`，payload 里是 `target`（任务号）且 `object.kind == "dispatch"`。
结果：真实 producer 产生的派工事件进冻结门时，冻结集合是空的，改已派工任务的 `expected` 不会报
`E_REVISION_DROPS_ACCEPTED`；显式塞 `task_id` 才会报。这是 producer/consumer 契约断裂。

## 要做的事

1. **统一契约**：冻结门同时接受（a）真实派工事件：`type` 为 `dispatch.requested`/`dispatch.ended`、
   `payload.target` 是任务号、`object.kind == "dispatch"`；与（b）旧口径 `payload.task_id`（历史兼容）。
   任务号字段解析集中一处（写 docstring），不要在两个分支里各拼一次。
2. **接缝测试（必须有）**：用 B3 的真实 producer（`dispatch.request()`/`end()` 或 CLI）在临时根写一对
   派工事件，再走 amend/冻结检查，改已派工任务的 `expected`/traces → 必须 `E_REVISION_DROPS_ACCEPTED`；
   未派工的任务可改。反例再覆盖：只有 requested 没有 ended、target 未知任务、旧 `task_id` 口径仍生效。
3. 不改变 `dispatch.py` 的事件字段（`target` 就是契约）；不改已注册图纸；不改 `drawing@6` 语义。
4. 全量测试必须全过（当前基线 1797；新增后数字自增），并确认 `tests.test_drawing_amend`、
   `test_task_freeze`、`test_dispatch_events`、`test_change_dependency_e2e` 仍 0。

## 验收

```
$env:PYTHONPATH='F:\codist\src'
py -m unittest tests.test_task_freeze tests.test_drawing_amend tests.test_dispatch_events tests.test_change_dependency_e2e
py -m unittest discover -s tests
py -m codist.flow check --ladder
```

## codex

写 `dispatch/M3/B6.5/codex-task.md`（只判：真实 producer 事件能否触发冻结、旧口径是否兼容、测试是否真会红），
跑：

```
Get-Content dispatch/M3/B6.5/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M3/B6.5/codex.md -
```

改到 **P0=0 / P1=0**（P2 说明），再跑验收。

## 交付

- `dispatch/M3/B6.5/report.md`（契约口径、接缝测试、命令/exit code、全量测试数、P0/P1/P2）。
- `dispatch/M3/B6.5/DONE.md`（一行 `P0=0 P1=0 P2=n`）。
- 不注册、不写账本、不提交 Git。
