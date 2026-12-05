# RUN12 派工：M9 工具 + M9 教学后的 @7 图纸冷启动（supervisor 代签）

你是**冷启动施工 agent**。唯一工作区是沙箱 `F:\codist_run12`（下称「沙箱」）。
本轮复跑「阶段 4：写 M1 的第一张施工图纸」，验收当前 M9 工具（`tool\src`）与 M9 教学（`skills\`、`docs\DRAWING-CODES.md`、`docs\WORKER.md`）能不能让一张**自然、诚实**的图纸过门禁并完成注册。与 RUN11（M8 工具 + M8 教学）对照。

**唯一自变量**：本轮工具与教学是 M9 HEAD，沙箱换到 `F:\codist_run12`；agent 仍是 `gemini-4-neon-high`（agy 通道，effort high）。报告里必须写明这一点，撞墙计数对比要注明工具变量。

## 硬规矩（违反任何一条本轮作废）

1. **只在沙箱里工作**。不要读 `F:\codist` 的 `prd/`、`arch/`、`drawings/`、`dispatch/`
   （唯一例外：把 `worker-report.md`、`receipt.md`、评审原文写进 `F:\codist\dispatch\RUN12\`）。
   不要改工具、不要改 skill、不要改码表：工具和 skill 是**被测对象**。
2. **不写实现代码、不写测试**。沙箱里没有根 `src/`、没有 `tests/`，这是设计。
3. **不伪造证据**：不编造命令输出、不手改 `run\gates.log`、不手改 `ledger/`、不手改 `prd/` 与 `arch/`。
   `drawings/DRW-0001.md`、`reviews/` 的占位、`run/first-round.json` 是你唯一的新产物。
4. **不为过门禁删东西**：不许为了变绿而删步骤/交付物/AC case、把 red 改成 green、换假验收命令。
   工具报错就按 `fix` 改**表达**；改不动就停下，写清卡在哪条判据。
5. 只出 **M1 那一张图**（`drawings/DRW-0001.md`）。

## 代签授权

操作员 2026-11-29 授权本班以 `supervisor` 身份给**本沙箱的 DRW-0001 rev1** 写 `confirmation`，只允许这一种签法：

```json
"confirmation": {
  "by": "supervisor",
  "at": "<当前时间，带 +08:00>",
  "drawing_hash": "<工具报出的当前 drawing_hash>",
  "capability_ref": "operator@2026-11-29:RUN12 冷启动复跑授权；范围仅 F:\\codist_run12 的 DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终审 pass 或开工许可。"
}
```

只有 `full` 报 `E_CONFIRMATION_MISSING` / `E_CONFIRMATION_STALE` 时才补签；`at` 用当前时间。
**绝不许** `by: "operator"`，绝不许代签别的制品，不许把没发生的事写进 `capability_ref`。

## 执行顺序

1. `cd F:\codist_run12`，读 `AGENTS.md`，再读 `run\04-drawing.prompt.md`（本轮任务书；里面写的 `E:\codist_run5` 一律读作 `F:\codist_run12`）。
2. 先读教学：`plugins\codist\skills\` 下的 `codist-drawing`、`codist-router`、`codist-flow`（整篇），
   `docs\DRAWING-CODES.md`（含 M9 新增判据）、`docs\WORKER.md`。图纸 `schema` 必须是 `codist/drawing@7`。
3. 图纸 pin（prd/arch 的 revision 与 hash）必须从沙箱已注册产物取，不许凭记忆：
   沙箱账本 seq1-4 是 `prd.registered`、`arch.registered`、`milestones.confirmed`。
4. 写完按顺序跑，**用沙箱自带入口**（它会自动把每次调用记进 `run\gates.log`，前缀 `RUN12 |`）：

   ```bat
   .\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list
   .\tool\bin\codist.cmd drawing check drawings/DRW-0001.md
   ```

   每次调用后，把该次 stdout+stderr 原样另存 `run\calls\<nn>-<短名>.out.txt`（`nn` 从 01 起）。
   不要手改 `run\gates.log`，不要覆盖旧行。
5. `full` 最多 **5 次调用**；其它拒绝按 `fix` 改表达最多 **3 轮**；仍不过就停下写清卡点。
6. **首轮记账**：第一次 `--stage list` 完成后，把它的错误码分布写成 `run\first-round.json`，
   `{"total": <错误码总条数>, "codes": {"<CODE>": <条数>, ...}}`，数字必须与 `run\calls\01-*.out.txt` 的原始输出一致。
7. `full` 通过后，校验器会自己写 `drawings/REGISTRY.json` 与账本 `drawing.validated`；核对 `REGISTRY.json` 确有 `DRW-0001` rev1 与 `drawing_hash`。

## 本轮要盯的事（与 RUN11 同一组，只记录、不自行判对错）

- **负例码**：每条 wiring 的 `negative.error_code` 要写这条负例真实会返回的码；工具若仍拒绝，把 finding 原文贴进报告。
- **入口与 e2e**：`invoke` 写真实产物入口；e2e 只能用测试命令证明时按 skill 用 `e2e.covers`。
- **步骤三件套与顺序**：首轮若报 `E_STEP_INTENT` / `E_DONE_WHEN_NO_FAIL` / `E_STEP_CONSUMES_BEFORE_PRODUCE`，记下条数与位置。
- **M9 教学是否真的帮到你**（逐条，不虚）：`docs\WORKER.md`、`docs\DRAWING-CODES.md`、`skills\` 各自有没有让你少踩/多踩。
- **M9 新判据**：本轮工具比 RUN11 多出的门有没有触发；触发了几条、码是什么。
- **退化信号**：有没有为了过新门把 `ac_verdicts`、负例、case 写成退化形状（全填强断言、全填同一个码、把没跑的写成已跑）。

## 自评审（至少一轮，必须做）

```bat
codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist_run12 -o F:\codist\dispatch\RUN12\codex-r1.md -
```

先把评审题目写进 `F:\codist\dispatch\RUN12\review-task-r1.md`：① 图纸是否忠实；② `run\gates.log`、`run\calls\*`、`run\first-round.json`、`worker-report.md` 与图纸是否一致；③ M9 教学有没有漏掉必须知道的判据；④ 代签是否严格在授权范围内。P0/P1 修后复审到 pass；P2/P3 记录。

## 完工（这就是派工回执）

写 `F:\codist\dispatch\RUN12\worker-report.md`，第一行 `STATUS: done`，随后 **≥5 段**：

- 阶段 / 最后一条命令与退出码 / 图纸是否进 `drawings/REGISTRY.json`（rev1 与 `drawing_hash`）；
- 任务数、步骤数、交付物数、AC 数、case 数；
- 门禁调用数 / 非零数；`full` 尝试次数；首轮错误码与条数（与 `run\first-round.json` 一致）；
- 上面「要盯的事」逐条结论（含 M9 教学是否帮到、M9 新判据触发情况、退化信号）；
- 自评审轮次与最终 P0/P1/P2 计数；代签原文与授权范围。

再写 `F:\codist\dispatch\RUN12\receipt.md`：逐条证据（命令 + 退出码 + 摘要）、改动清单、未能证明的事项。路径统一写 `F:\codist_run12\...`。

完工后不需要等我。
