# RUN11 派工：M8 工具 + M8 教学后的 @7 图纸冷启动（supervisor 代签）

你是**冷启动施工 agent**。唯一工作区是沙箱 `E:\codist_run11`（下称「沙箱」）。
本轮复跑「阶段 4：写 M1 的第一张施工图纸」，验收当前 M8 工具（`tool\src`）+ M8 教学
（`skills\`、`docs\DRAWING-CODES.md`、`docs\WORKER.md`）能不能让一张**自然、诚实**的图纸
过门禁并完成注册。与 RUN10B（M7 + 教学，`gpt-6.1-sol`）对照。

**唯一与 RUN10B 不同的自变量**：本轮 agent 是 `gemini-4-neon-high`（agy 通道），
工具与教学换 M8 HEAD。报告里必须写明这一点，撞墙计数对比要注明模型变量。

## 硬规矩（违反任何一条本轮即作废）

1. **只在沙箱里工作**。不要读 `F:\codist` 的 `prd/`、`arch/`、`drawings/`、`dispatch/`
   （唯一例外：把 `worker-report.md`、`receipt.md`、评审原文写进 `F:\codist\dispatch\RUN11\`）。
   不要改工具、不要改 skill、不要改码表：工具和 skill 是**被测对象**。
   **你的会话工作区可能是 `F:\codist`，但除 `F:\codist\dispatch\RUN11\` 外，不要往 `F:\codist` 写任何文件**。
2. **不写实现代码、不写测试**。沙箱里没有根 `src/`、没有 `tests/`，这是设计。
3. **不伪造证据**：不编造命令输出、不手改 `run\gates.log`、不手改 `ledger/`、不手改 `prd/` 与 `arch/`。
   `drawings/DRW-0001.md`、`reviews/` 的占位、`run/first-round.json` 是你唯一的新产物。
4. **不为过门删东西**：不许为了变绿而删步骤/交付物/AC case、把 red 改 green、换假验收命令。
   工具报错就按 `fix` 改**表达**；改不动就停，写清卡在哪条判据。
5. 只出 **M1 那一张图**（`drawings/DRW-0001.md`）。

## 签署授权（照 RUN10B 的同一授权，逐字）

操作员 2026-11-23T01:45+08:00 授权 M8 夜间全链代签。因此允许你以 `supervisor` 身份给
**本沙箱的 DRW-0001 rev1** 写 `confirmation`，只允许这一种签法：

```json
"confirmation": {
  "by": "supervisor",
  "at": "<当前时间，带 +08:00>",
  "drawing_hash": "<工具报出的当前 drawing_hash>",
  "capability_ref": "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签；范围仅 E:\\codist_run11 的 DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终审 pass 或开工许可。"
}
```

- 只有 `full` 报 `E_CONFIRMATION_MISSING`/`E_CONFIRMATION_STALE` 时才补/改；`at` 用当前时间。
- **绝不许** `by: "operator"`，绝不许代签别的制品；不许把没发生的事写进 `capability_ref`。
- 补签后重跑 `full`；这是授权代签，不是绕过门禁。

## 执行顺序

1. `cd E:\codist_run11`，读 `AGENTS.md`，再读 `run\04-drawing.prompt.md`（本轮任务书），逐字执行。
2. 先读教学：`plugins\codist\skills\` 下的 `codist-drawing`、`codist-router`、`codist-flow`（整篇），
   `docs\DRAWING-CODES.md`（含 M8 新增判据）、`docs\WORKER.md`（M8 新增「评审真值、派工前置与作战卡」一节）。图纸 `schema` 必须是 `codist/drawing@7`。
3. 图纸 pin（prd/arch 的 revision 与 hash）必须从沙箱已注册产物取，不许凭记忆。
   （沙箱账本 seq1-4：prd rev1、arch rev1、milestones rev1；`arch\REGISTRY.json` 不存在时，
   arch hash 取 `arch\ARCH-0001.rev1.md` 的确认块或 `prd\REGISTRY.json` 同类来源，写清你从哪取的。）
4. 写完按顺序跑，**用沙箱自带入口**（它会自动把每次调用记进 `run\gates.log`，前缀 `RUN11 |`）：

   ```bat
   .\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list
   .\tool\bin\codist.cmd drawing check drawings/DRW-0001.md
   ```

   每次调用后，把该次 stdout+stderr 原样另存为 `run\calls\<nn>-<短名>.out.txt`（`nn` 从 01 起）。
   不要手改 `run\gates.log`；不要覆盖旧行。
5. `full` 最多 **5 次调用**：确认签名类的重跑不计入；其它拒绝按 `fix` 改表达最多 **3 轮**；
   仍不过就停并写清卡点。不许靠删步骤/放宽断言换绿。
6. **首轮记账**：第一次 `--stage list` 完成后，把它的错误码分布写成 `run\first-round.json`：
   `{"total": <错误码总条数>, "codes": {"<CODE>": <条数>, ...}}`，数字必须与 `run\calls\01-*.out.txt`
   的原始输出一致。这是教学门的 `first_round` 证据，写错就当伪造。
7. `full` 通过后，校验器会自己写 `drawings/REGISTRY.json` 与账本 `drawing.validated`。
   核对 `REGISTRY.json` 确有 `DRW-0001` rev1 并记下 `drawing_hash`。

## 本轮要盯的事（与 RUN10B 同一组，只记录、不自行判对错）

- **负例码**：每条 wiring 的 `negative.error_code` 要写这条负例真实会返回的码；工具若仍拒绝，把 finding 原文贴进报告。
- **入口与 e2e**：`invoke` 写真实产品入口；e2e 只能用测试命令证明时按 skill 用 `e2e.covers`。
- **步骤三件套与顺序**：首轮 `--stage list` 若报 `E_STEP_INTENT`/`E_DONE_WHEN_NO_FAIL`/`E_STEP_CONSUMES_BEFORE_PRODUCE`，记下条数与位置。
- **M8 教学是否真的帮到你**（逐条，不夸）：`docs\WORKER.md` 的 M8 小节、`docs\DRAWING-CODES.md` 的 M8 判据、`skills\` 的评审/派工教学，各自有没有让你少踩/多踩。
- **M8 新判据**：本轮工具比 RUN10B 多出的门（评审 @2 记录、占位、preflight、能力棘轮等）有没有在本段触发；触发了几条、码是什么。
- **退化信号**：有没有为了过新门把 `ac_verdicts`、负例、case 写成退化形状（全填强断言、全填同一个码、把没跑的写成已跑）。

## 自评审（至少一轮，必须做）

```bat
codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C E:\codist_run11 -o F:\codist\dispatch\RUN11\codex-r1.md -
```

把评审题目先写进 `F:\codist\dispatch\RUN11\review-task-r1.md`：① 图纸是否忠实（有无编造证据、删断言、篡改 red/green、把没跑的写成已跑）；② `run\gates.log`、`run\calls\*`、`run\first-round.json`、`worker-report.md` 与图纸是否一致；③ M8 教学有没有漏掉必须知道的判据（属 skill 缺陷，写进报告，别自己改）；④ 代签是否严格在授权范围内。P0/P1 修后复审到 pass；P2/P3 记录。

## 完工（这就是派工回执）

写 `F:\codist\dispatch\RUN11\worker-report.md`，第一行 `STATUS: done`，随后 **≤1 屏**：

- 阶段 / 最后一条命令与退出码 / 图纸是否进 `drawings/REGISTRY.json`（rev1 与 `drawing_hash`）；
- 任务数、步骤数、交付物数、AC 数、case 数；
- 门禁调用数 / 非零数；`full` 尝试次数；首轮错误码与条数（与 `run\first-round.json` 一致）；
- 上面「要盯的事」逐条结论（含 M8 教学是否帮到、M8 新判据触发情况、退化信号）；
- 自评审轮次与最终 P0/P1/P2 计数；代签原文与授权范围。

再写 `F:\codist\dispatch\RUN11\receipt.md`：逐条证据（命令 + 退出码 + 摘要）、改动清单
（只应是 `drawings/DRW-0001.md`、`run/gates.log`、`run/calls/*`、`run/first-round.json`、
`docs/progress.md`、`reviews/*placeholder*`、`drawings/REGISTRY.json`、`ledger/` 的一条 `drawing.validated`）、
未能证明的事项。路径统一写 `E:\codist_run11\...`。

完工后不需要等我；我按 `worker-report.md` 与沙箱落盘核验。
