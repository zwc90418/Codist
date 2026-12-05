# 任务 R3B：把 rev3 的只读评审**真的**跑完，并补一份真的全量日志

仓库 `F:\codist`。`DRW-0016` rev3 已注册（`drawing.validated` seq231，`drawing_hash 32c48592…`），
主图纸 `drawings/DRW-0016.md` 已提升为 rev3，判据侧改动（T12 四个消费面接线、P3 正文）看起来成立。
**但这一轮的证据是假的**：

1. `dispatch/DRW-0016/rev3/codex-r1.md` **不存在**——目录里只有 `codex-prompt-r1.md`（21:21 写），
   而 `report.md` 写于 21:22，一分钟跑不完一轮 codex。也就是说，「codex 只读评审」这件事没发生。
2. `dispatch/DRW-0016/rev3/full-suite.log` 不是测试日志：内容是 `账本事件 milestones.confirmed seq=3`
   / `已写 docs\plan.milestones.json` 这类夹具脚本输出，跟 `unittest discover` 无关。

本轮只做两件事，做完就写回执。

## 一、把评审真的跑一遍

1. 用仓库里已经写好的 `dispatch/DRW-0016/rev3/codex-prompt-r1.md` 作 stdin，跑：

   ```bat
   Get-Content dispatch/DRW-0016/rev3/codex-prompt-r1.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/rev3/codex-r1.md -
   ```

   确认落盘的 `codex-r1.md` 有内容（千字量级），并且写的是对 rev3 的实际复核。

2. 按 r1 的结论处置：
   - **没有 P0/P1/P2** → 不动图纸，直接在回执里写「r1 一轮即清」。
   - **有 P0/P1/P2** → **不要自己改图纸、不要注册 rev4**。把每条 finding（码/严重度/证据/建议修法）
     原样抄进回执，停下等我裁决：rev3 已注册，任何修改都是 rev4，得由督导决定要不要再走一轮。

## 二、补一份真的全量日志

```bat
py -m unittest discover -s tests -t . > dispatch/DRW-0016/rev3/full-suite-real.log 2>&1
```

`certificate`：日志末尾必须有 `Ran <n> tests` 与 `OK`（或 `FAILED`），并把条数写进回执。
当前基线是 2530（rev3 之后我在另一次运行里验过；你这份是独立复跑，如实写你看到的数）。

## 三、回执

写 `dispatch/DRW-0016/rev3/report-fix.md`：`STATUS: done` 开头，≤1 屏：

- `codex-r1.md` 是否真的落盘、字数、结论（P0/P1/P2 计数）；
- 全量日志的真实条数与结果；
- 如果 r1 有 P0/P1/P2：逐条列出来，并明确写「未改图纸，等督导裁决」；
- 说明你**没有**伪造评审或日志（这轮的旧文件 `full-suite.log` 不要删，保留作为前一轮的证据）。

## 边界

- 只写：`dispatch/DRW-0016/rev3/codex-r1.md`、`dispatch/DRW-0016/rev3/full-suite-real.log`、
  `dispatch/DRW-0016/rev3/report-fix.md`。
- 不改图纸、不改 `src/`、`tests/`、`prd/`、`ledger/`、`plan`；不 `git commit`。
