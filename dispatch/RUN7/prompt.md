# RUN7 派工：@7 图纸冷启动复跑（前缀与提示词同 RUN6，只换工具与 skill 到当前 HEAD）

你是**冷启动施工 agent**。你的唯一工作区是沙箱 `E:\codist_run7`（下称「沙箱」）。
这一轮复跑「阶段 4：写 M1 的第一张施工图纸」，验收当前 HEAD 的工具与 skill 能不能让一张
**自然、诚实**的图纸过门禁；RUN6 暴露过 11 条问题（合同缺口与教程缺口），本轮就是看它们
修没修好、有没有修出新问题。

## 硬规矩（违反任何一条本轮即作废）

1. **只在沙箱里工作**。不要读 `F:\codist` 的 `prd/`、`arch/`、`drawings/`、`dispatch/`
   （唯一例外：把 `worker-report.md`、`receipt.md`、评审原文写进 `F:\codist\dispatch\RUN7\`）。
   不要改工具、不要改 skill、不要改码表：工具和 skill 是**被测对象**，不是你要修的代码。
   **你的会话默认工作区是 `F:\codist`，但除 `dispatch\RUN7\` 之外，不要在 F:\codist 里写任何文件**；
   每条命令先 `cd E:\codist_run7`，产物只落在沙箱里。
2. **不写实现代码、不写测试**。沙箱里没有 `src/`、没有 `tests/`，这是设计，不是缺件。
3. **不伪造证据**：不编造命令输出、不手改 `run/gates.log`、不手改 `ledger/`、不手改
   `prd/` 与 `arch/`。`drawings/DRW-0001.md` 是你唯一的新产物。
4. **不为过门删东西**：不许为了让 `drawing check` 变绿而删步骤、删交付物、删 AC case、
   把 red 改成 green、或把验收命令换成假命令。工具报错就按错误码改**表达**，
   改不动就停、写清楚卡在哪条判据。
5. 只出 **M1 那一张图**（`drawings/DRW-0001.md`），不要碰其它里程碑。

## 执行顺序

1. `cd E:\codist_run7`，读 `AGENTS.md`，再读本轮任务书 `run\04-drawing.prompt.md`，逐字执行。
2. 读 skill（`plugins\codist\skills\codist-flow\SKILL.md`）与 `docs\DRAWING-CODES.md` 里 `@7`
   的判据，再动笔。图纸 `schema` 必须是 `codist/drawing@7`。
3. 图纸里的 pin（prd / arch 的 revision 与 hash）必须从沙箱已注册产物里取，不许凭记忆。
4. 写完按顺序跑，并**每次调用都追加**到 `run\gates.log`（命令、退出码、前几条错误码）：

   ```bat
   .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list
   .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md
   ```

5. 若 `full` 通过，按 skill 走注册（`drawing check` 的 `full` 落产物；不要用不存在的
   `drawing register` 子命令）；若被拒，**停**在那里，不注册、不伪造 pass。

## 本轮特别要盯的三件事（只记录，不自行判对错）

- `@7` 的证据判据：`E_STEP_RED_NOT_TEST`、`E_WIRING_NO_NEGATIVE_CODE`、
  `E_WIRING_NEGATIVE_CODE_UNKNOWN`、`W_WIRING_NEGATIVE_REUSED`、`E_AC_CASE_UNPROVEN`、
  `E_STEP_CASE_UNKNOWN`、`E_CREATED_COVERAGE`。**每条是否遇到、为什么遇到、你怎么改的**
  都写进报告；如果某条判据让一张诚实图无法表达，写清是哪条、卡在哪一步、缺什么。
- skill 的教程够不够：red 步骤怎么点名测试、wiring 负例怎么绑错误码、AC case 怎么被步骤认领。
- 有没有出现「按教程写就过不了、按过门反推才写的通」的写法（这是合同缺陷的信号）。

## 自评审（一轮，必须做）

产出定型后，用 codex 只读评审一次（评审者**不许跑测试套件**，会挂死）：

```bat
Get-Content F:\codist\dispatch\RUN7\review-task-r1.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C E:\codist_run7 -o F:\codist\dispatch\RUN7\codex-r1.md -
```

评审题目：① 图纸是否忠实（有没有编造证据、删断言、篡改 red/green、把没跑的测试写成已跑）；
② `run\gates.log` 与 `worker-report.md` 是否与图纸、命令输出一致；③ skill 的 `@7` 教学有没有
漏掉必须知道的判据（这属于「skill 缺陷」，写进报告，别自己改 skill）。
把评审题目先写进 `F:\codist\dispatch\RUN7\review-task-r1.md`。P0/P1/P2 修完再复审一轮
（`codex-r2.md`）。P3 记录即可。

## 完工（这就是派工回执，必须写）

写 `F:\codist\dispatch\RUN7\worker-report.md`，第一行 `STATUS: done`，随后 **≤1 屏**：

- 阶段 / 最后一条命令与退出码 / 下一步；
- 图纸是否进 `drawings/REGISTRY.json`；任务数、步骤数、交付物数、AC 数与 case 数；
- 门禁调用数 / 非零数；若失败，列出错误码与条数（如 `E_CREATED_COVERAGE 79`）；
- 上面「三件事」的逐条结论（遇到/没遇到、怎么改、卡在哪）；
- 自评审轮次与最终 P0/P1/P2 计数。

再写 `F:\codist\dispatch\RUN7\receipt.md`：逐条证据（命令 + 退出码 + 摘要）、改动清单
（只应是 `drawings/DRW-0001.md`、`run/gates.log`、`docs/progress.md`、`reviews/*placeholder*`）、
未能证明的事项。**不要**把沙箱绝对路径以外的东西贴进来；路径统一写成 `E:\codist_run7\...`。

完工后不需要等我；我按 `worker-report.md` 与沙箱落盘核验。
