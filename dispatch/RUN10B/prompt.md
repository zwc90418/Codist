# RUN10B 派工：M7 工具 + S-01/S-02 教学修复后的 @7 图纸冷启动（supervisor 代签）

你是**冷启动施工 agent**。唯一工作区是沙箱 `E:\codist_run10b`（下称「沙箱」）。
本轮复跑「阶段 4：写 M1 的第一张施工图纸」，验收当前 HEAD（M7 完工态 + RUN10B-FIX
的两片教学修复）能不能让一张**自然、诚实**的图纸过门禁并完成注册。
与 RUN9（M6）、RUN10（M7，未注册）对照；本轮只多两件事：S-01/S-02 教学修复、
以及操作员授权的 supervisor 代签。

## 硬规矩（违反任何一条本轮即作废）

1. **只在沙箱里工作**。不要读 `F:\codist` 的 `prd/`、`arch/`、`drawings/`、`dispatch/`
   （唯一例外：把 `worker-report.md`、`receipt.md`、评审原文写进 `F:\codist\dispatch\RUN10B\`）。
   不要改工具、不要改 skill、不要改码表：工具和 skill 是**被测对象**，不是你要修的代码。
   **你的会话工作区可能是 `F:\codist`，但除 `F:\codist\dispatch\RUN10B\` 外，不要往 `F:\codist` 写任何文件**；
   每条命令先 `cd E:\codist_run10b`，产物只落在沙箱里。
2. **不写实现代码、不写测试**。沙箱里没有 `src/`、没有 `tests/`，这是设计，不是缺件。
3. **不伪造证据**：不编造命令输出、不手改 `run/gates.log`、不手改 `ledger/`、不手改
   `prd/` 与 `arch/`。`drawings/DRW-0001.md` 是你唯一的新产物。
4. **不为过门删东西**：不许为了让 `drawing check` 变绿而删步骤、删交付物、删 AC case、
   把 red 改成 green、或把验收命令换成假命令。工具报错就按错误码改**表达**，
   改不动就停、写清楚卡在哪条判据。
5. 只出 **M1 那一张图**（`drawings/DRW-0001.md`），不要碰其它里程碑。

## 签署授权（本轮唯一新增的权限，逐字照做）

操作员 2026-11-21 明确裁定：**冷启动实验都由 supervisor 代签**。因此本轮允许你以
`supervisor` 身份给**本沙箱的 DRW-0001 rev1** 写 `confirmation`，但只允许这一种签法：

```json
"confirmation": {
  "by": "supervisor",
  "at": "<当前时间，带 +08:00 时区>",
  "drawing_hash": "<工具报出的当前 drawing_hash>",
  "capability_ref": "operator 2026-11-21 在本会话明确授权：冷启动实验由 supervisor 代签；范围仅 E:\\codist_run10b 的 DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终审 pass 或开工许可。"
}
```

- 只有当 `full` 报 `E_CONFIRMATION_MISSING` 或 `E_CONFIRMATION_STALE` 时才补/改这个块；
  `at` 用当前时间。若报 `E_CONFIRMATION_MISSING` 拿不到当前值，先把 `drawing_hash`
  写成 64 个 `0` 再跑一次，从 `E_CONFIRMATION_STALE` 的 `fix` 里抄当前值，再改回。
- **绝不许** `by: "operator"`，绝不许代签别的图纸/里程碑/架构，绝不许把 `capability_ref`
  写成“已获独立评审通过”之类没有发生的事。
- 补签后重跑 `full`；这是**授权代签**，不是绕过门禁。报告里要原样引用上面这段授权。

## 执行顺序

1. `cd E:\codist_run10b`，读 `AGENTS.md`，再读本轮任务书 `run\04-drawing.prompt.md`，逐字执行。
2. 读 skill（`plugins\codist\skills\` 下的 `codist-drawing`、`codist-router`，以及遗留整篇
   `codist-flow\SKILL.md`）与 `docs\DRAWING-CODES.md` 里 `@7` 的判据，再动笔。
   **出图片新增了「当前 @7 必读判据」小节**：先逐条对照它，再写。
   图纸 `schema` 必须是 `codist/drawing@7`。
3. 图纸里的 pin（prd / arch 的 revision 与 hash）必须从沙箱已注册产物里取，不许凭记忆。
4. 写完按顺序跑，并**每次调用都追加**到 `run\gates.log`（命令、退出码、前几条错误码）。
   每个调用行必须以 `RUN10B | <命令> | exit=<码>` 开头；错误码可以跟在同一行
   ` | codes=...`，但 `exit=` 必须在码段之前；`ANNOTATION` 行只用于人工说明，
   **不算调用**；不要改写旧行。

   ```bat
   .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list
   .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md
   ```

5. **预算内迭代**：`full` 最多 **5 次调用**。
   - 若是 `E_CONFIRMATION_MISSING` / `E_CONFIRMATION_STALE`：按上面的授权补签后重跑，
     这类重跑不占“修表达”的预算；
   - 其它拒绝：按 `fix` 改表达，最多改 **3 轮**；仍不过就停，写清卡在哪条判据；
   - 不允许靠删步骤/删 case/放宽断言来换绿。
6. `full` 通过后，校验器会自己写 `drawings/REGISTRY.json` 与账本 `drawing.validated`；
   不要手写 registry 或账本。核对 `REGISTRY.json` 里确有 `DRW-0001` rev1，并记下 `drawing_hash`。

## 本轮要盯的事（与 RUN9/RUN10 同一组，只记录、不自行判对错）

- **负例码**：每条 wiring 的 `negative.error_code` 要写这条负例**真实会返回**的码
  （账本拒绝就写 `E_SEGMENT_TAMPERED` / `E_HEAD_MISMATCH` / `E_CAPABILITY`，不要统一退成
  `E_FIELD_MISSING`）。工具若仍拒绝，把 finding 原文贴进报告——这是合同缺陷，不是你要绕的。
- **入口与 e2e**：`invoke` 写**真实产品入口**；e2e 只能用测试命令证明时按 skill 用 `e2e.covers`。
  **不要**为了过门把所有入口改写成离线测试套件。
- **步骤三件套与顺序**：首轮 `--stage list` 若报 `E_STEP_INTENT` / `E_DONE_WHEN_NO_FAIL` /
  `E_STEP_CONSUMES_BEFORE_PRODUCE`，记下条数与所在步骤。
- **M7 是否改变了本段可读面**：M7 新增的是 worker 运行时（`worker/*.md`、`docs/WORKER.md`），
  不在本段 04 的必读清单里。如果你在沙箱里**找不到**任何与 M7 有关的教学增量，如实写
  “本段未读到 M7 增量”；如果你读到了，写清路径。
- **S-01/S-02 修复是否真的帮到你**：逐条写“出图片的新小节有没有让我少踩/多踩”、
  “评审片的三轴教学有没有让我把 `mode/stage` 写成机器事实”。这是本轮的教学验证，
  不是让你夸它。
- **退化信号**：报告里明确回答「有没有为了过新门把 `ac_verdicts`、负例、case 写成退化形状
  （全填强断言、全填同一个码、把没跑的写成已跑）」。这类信号比错误码更重要。

## 自评审（两轮，必须做）

产出定型后，用 codex 只读评审一次（评审者**不许跑测试套件**，会挂死）：

```bat
Get-Content F:\codist\dispatch\RUN10B\review-task-r1.md -Raw -Encoding UTF8 | codex exec -m gpt-6.1-sol -c model_reasoning_effort="high" -s read-only --skip-git-repo-check -C E:\codist_run10b --add-dir F:\codist\dispatch\RUN10B -o F:\codist\dispatch\RUN10B\codex-r1.md -
```

评审题目：① 图纸是否忠实（有没有编造证据、删断言、篡改 red/green、把没跑的测试写成已跑）；
② `run\gates.log`、`worker-report.md` 与图纸、命令输出是否一致；③ 新加的 `@7` 教学与
三轴教学有没有漏掉必须知道的判据（属于「skill 缺陷」，写进报告，别自己改 skill）；
④ 代签是否严格落在授权范围内。把评审题目先写进 `F:\codist\dispatch\RUN10B\review-task-r1.md`。
P0/P1/P2 修完再复审一轮（`codex-r2.md`）。P3 记录即可。

若 `codex exec` 因沙箱/策略起不来：记录原始报错，改用**独立无历史 agent**（同 `gpt-6.1-sol`/high）
做只读评审，把评审原文落盘，并在报告里明确“不是 CLI 成功”；不许把没发生的评审写成发生。

## 完工（这就是派工回执，必须写）

写 `F:\codist\dispatch\RUN10B\worker-report.md`，第一行 `STATUS: done`，随后 **≤1 屏**：

- 阶段 / 最后一条命令与退出码 / 下一步；
- 图纸是否进 `drawings/REGISTRY.json`（rev1 与 `drawing_hash`）；任务数、步骤数、交付物数、
  AC 数与 case 数；
- 门禁调用数 / 非零数；`full` 尝试次数；若失败，列出错误码与条数；
- 上面“要盯的事”的逐条结论（含 S-01/S-02 是否帮到、M7 是否读到、退化信号）；
- 自评审轮次与最终 P0/P1/P2 计数；代签原文与授权范围。

再写 `F:\codist\dispatch\RUN10B\receipt.md`：逐条证据（命令 + 退出码 + 摘要）、改动清单
（只应是 `drawings/DRW-0001.md`、`run/gates.log`、`docs/progress.md`、`reviews/*placeholder*`、
`drawings/REGISTRY.json`、`ledger/` 的 `drawing.validated` 一条）、未能证明的事项。
路径统一写成 `E:\codist_run10b\...`。

完工后不需要等我；我按 `worker-report.md` 与沙箱落盘核验。
