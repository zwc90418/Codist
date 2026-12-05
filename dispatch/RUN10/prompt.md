# RUN10 派工：M7 工具下的 @7 图纸冷启动复跑（前缀、提示词、模型同 RUN9，只换工具与 skill 到 M7 HEAD）

你是**冷启动施工 agent**。你的唯一工作区是沙箱 `E:\codist_run10`（下称「沙箱」）。
这一轮复跑「阶段 4：写 M1 的第一张施工图纸」，验收**当前 HEAD（M7 完工态）**的工具与 skill
能不能让一张**自然、诚实**的图纸过门禁；并与 RUN9（M6 完工态）对比，看产物与撞墙次数有没有变化。

## 硬规矩（违反任何一条本轮即作废）

1. **只在沙箱里工作**。不要读 `F:\codist` 的 `prd/`、`arch/`、`drawings/`、`dispatch/`
   （唯一例外：把 `worker-report.md`、`receipt.md`、评审原文写进 `F:\codist\dispatch\RUN10\`）。
   不要改工具、不要改 skill、不要改码表：工具和 skill 是**被测对象**，不是你要修的代码。
   **你的会话工作区可能是 `F:\codist`，但除 `F:\codist\dispatch\RUN10\` 外，不要往 `F:\codist` 写任何文件**；
   每条命令先 `cd E:\codist_run10`，产物只落在沙箱里。
2. **不写实现代码、不写测试**。沙箱里没有 `src/`、没有 `tests/`，这是设计，不是缺件。
3. **不伪造证据**：不编造命令输出、不手改 `run/gates.log`、不手改 `ledger/`、不手改
   `prd/` 与 `arch/`。`drawings/DRW-0001.md` 是你唯一的新产物。
4. **不为过门删东西**：不许为了让 `drawing check` 变绿而删步骤、删交付物、删 AC case、
   把 red 改成 green、或把验收命令换成假命令。工具报错就按错误码改**表达**，
   改不动就停、写清楚卡在哪条判据。
5. 只出 **M1 那一张图**（`drawings/DRW-0001.md`），不要碰其它里程碑。

## 执行顺序

1. `cd E:\codist_run10`，读 `AGENTS.md`，再读本轮任务书 `run\04-drawing.prompt.md`，逐字执行。
2. 读 skill（`plugins\codist\skills\` 下的 `codist-drawing`、`codist-router`，以及遗留整篇
   `codist-flow\SKILL.md`）与 `docs\DRAWING-CODES.md` 里 `@7` 的判据，再动笔。
   图纸 `schema` 必须是 `codist/drawing@7`。
3. 图纸里的 pin（prd / arch 的 revision 与 hash）必须从沙箱已注册产物里取，不许凭记忆。
4. 写完按顺序跑，并**每次调用都追加**到 `run\gates.log`（命令、退出码、前几条错误码）。
   每个调用行必须以 `RUN10 | <命令> | exit=<码>` 开头；错误码可以跟在同一行
   ` | codes=...`，但 `exit=` 必须在码段之前；`ANNOTATION` 行只用于人工说明，
   **不算调用**；不要改写旧行。

   ```bat
   .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list
   .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md
   ```

5. 若 `full` 通过，按 skill 走注册（`drawing check` 的 `full` 落产物；不要用不存在的
   `drawing register` 子命令）；若被拒，**停**在那里，不注册、不伪造 pass。

## 本轮特别要盯的事（与 RUN9 同一组，只记录、不自行判对错）

- **负例码**：每条 wiring 的 `negative.error_code` 要写这条负例**真实会返回**的码
  （账本拒绝就写 `E_SEGMENT_TAMPERED` / `E_HEAD_MISMATCH` / `E_CAPABILITY`，不要统一退成
  `E_FIELD_MISSING`）。工具若仍拒绝，把 finding 原文贴进报告——这是合同缺陷，不是你要绕的。
- **入口与 e2e**：`invoke` 写**真实产品入口**；e2e 只能用测试命令证明时按 skill 用 `e2e.covers`。
  **不要**为了过门把所有入口改写成离线测试套件。
- **步骤三件套与顺序**：首轮 `--stage list` 若报 `E_STEP_INTENT` / `E_DONE_WHEN_NO_FAIL` /
  `E_STEP_CONSUMES_BEFORE_PRODUCE`，记下条数与所在步骤。

## 本轮新增要盯的事（M7 收口后的面）

1. **评审入口**：按 skill 用 `codist.review check --type drawing …`（或 skill 指出的等价入口）
   对这张图出结论，记录：三轴（`type`/`mode`/`stage`）是否由机器算出、报告是否需要
   `input` 哈希与 `coverage`、`ac_verdicts` 是否要求覆盖全部 AC。若 `review check` 拒绝或
   报缺件，把首行码与解法贴进报告（可能是教程没教会）。
2. **M7 是否改变了本段可读面**：M7 新增的是 worker 运行时（`worker/*.md`、`docs/WORKER.md`），
   不在本段 04 的必读清单里。如果你在沙箱里**找不到**任何与 M7 有关的教学增量，如实写
   “本段未读到 M7 增量”；如果你读到了，写清路径。
3. **退化信号**：报告里明确回答「有没有为了过新门把 `ac_verdicts`、负例、case 写成退化形状
   （全填强断言、全填同一个码、把没跑的写成已跑）」。这类信号比错误码更重要。

## 自评审（一轮，必须做）

产出定型后，用 codex 只读评审一次（评审者**不许跑测试套件**，会挂死）：

```bat
Get-Content F:\codist\dispatch\RUN10\review-task-r1.md -Raw -Encoding UTF8 | codex exec -m gpt-6.1-sol -c model_reasoning_effort="high" -s read-only --skip-git-repo-check -C E:\codist_run10 -o F:\codist\dispatch\RUN10\codex-r1.md -
```

评审题目：① 图纸是否忠实（有没有编造证据、删断言、篡改 red/green、把没跑的测试写成已跑）；
② `run\gates.log` 与 `worker-report.md` 是否与图纸、命令输出一致；③ skill 的 `@7` 与评审
教学有没有漏掉必须知道的判据（属于「skill 缺陷」，写进报告，别自己改 skill）。
把评审题目先写进 `F:\codist\dispatch\RUN10\review-task-r1.md`。P0/P1/P2 修完再复审一轮
（`codex-r2.md`）。P3 记录即可。

## 完工（这就是派工回执，必须写）

写 `F:\codist\dispatch\RUN10\worker-report.md`，第一行 `STATUS: done`，随后 **≤1 屏**：

- 阶段 / 最后一条命令与退出码 / 下一步；
- 图纸是否进 `drawings/REGISTRY.json`；任务数、步骤数、交付物数、AC 数与 case 数；
- 门禁调用数 / 非零数；若失败，列出错误码与条数；
- 上面六件事（RUN9 三条 + M7 三条）的逐条结论；
- 自评审轮次与最终 P0/P1/P2 计数。

再写 `F:\codist\dispatch\RUN10\receipt.md`：逐条证据（命令 + 退出码 + 摘要）、改动清单
（只应是 `drawings/DRW-0001.md`、`run/gates.log`、`docs/progress.md`、`reviews/*placeholder*`）、
未能证明的事项。路径统一写成 `E:\codist_run10\...`。

完工后不需要等我；我按 `worker-report.md` 与沙箱落盘核验。
