# RUN12B 派工：M9 工具的官方门禁注册段（续 RUN12 冷启动）

你是**冷启动施工 agent**，接手 RUN12 未跑完的官方门禁注册段。唯一工作区是沙箱 `F:\codist_run12`（下称「沙箱」）。

**执行通道**：本轮施工由 `codex` 通道执行（`gpt-6.2-sol`，effort high，可写模式）；agy 通道额度告罄，**不要**调用 agy。自评审仍用 `codex exec -m gpt-6.2-astra`。

## 上一班做到哪（事实，不是故事）

- RUN12 的 agent（同一个 agy 通道、`gemini-4-neon-high`、effort high）已在沙箱产出候选稿 `drawings\DRW-0001.md`（100,187 字节，现内容 `drawing_hash = 216f3c7dc1e7fb154a5779767092b7636f91f488cc8f6fcdc91cef3ec1faa242`），并用 codex `gpt-6.2-astra`（high）做了 **4 轮自评审**：r1 `fail`（P1×4）→ r2（P1×2）→ r3（P1×1）→ r4 **作者侧 pass（P0/P1/P2/P3 = 0/0/0/0）**。
- RUN12 的官方门禁**一次都没进入图纸判据**：沙箱账本前缀被上一班准备侧写坏（第 1 行 UTF-8 BOM、第 2/3 行中文乱码、`HEAD.json` 指向不存在的 `seq=5`），`drawing check --stage list` 与 `ledger verify --full` 都在读账本阶段以 `E_SEGMENT_TAMPERED` 短路退出。原始证据在 `F:\codist\dispatch\RUN12\worker-report.md` 与 `F:\codist\dispatch\RUN12\run-logs\broken-prefix\`。
- 上一班已把前缀修回干净的四事件（`prd.resigned` / `prd.registered` / `arch.registered` / `milestones.confirmed`，`HEAD.json` 的 `last_seq = 4`），`ledger verify --full` 现在 `exit=0`。**这是本班唯一的前提差异**。

## 本班职责

以官方入口把这**一张** `DRW-0001` rev1 送进门禁并完成注册：目标是在 `drawings\REGISTRY.json` 里看到 `DRW-0001` rev1 与 `drawing_hash`，账本写入 `drawing.validated`。

**你要以作者身份对这张图负责**：逐条核对候选稿是否忠实（`scope` 只认领 M1 的 REQ/AC、`prd`/`arch` pin 取自沙箱已注册产物、`negative.error_code` 是那条边真实会返的码、步骤三件套与 red/green 意图、`e2e` 与 `invoke` 的关系）。不对的地方改掉；**不许为了过门禁删步骤、删交付物、删 AC case、把 red 改成 green、把没跑的写成已跑**。

## 硬规矩（违反任何一条本班作废）

1. **只在沙箱里工作**。不要读 `F:\codist` 的 `prd/`、`arch/`、`drawings/`、`dispatch/`、`docs/`（唯一例外：把 `worker-report.md`、`receipt.md`、评审原文写进 `F:\codist\dispatch\RUN12B\`）。不要改工具、不要改 skill、不要改码表：工具与教学是**被测对象**。
2. **不写实现代码、不写测试**。沙箱里没有根 `src/`、没有 `tests/`，这是设计。
3. **不伪造证据**：不编造命令输出、不手改 `run\gates.log`、不手改 `ledger/`、不手改 `prd/` 与 `arch/`。`drawings/DRW-0001.md`、`dispatch/DRW-0001/dry-run.md`、`reviews/DRW-0001.rev1.placeholder.json`、`run/first-round.json`、`run/calls/*` 是你唯一的新产物。
4. **改不动就停下**：写清卡在哪条判据、哪个错误码、`fix` 原文是什么。不要为了变绿改判据。
5. 只出 M1 那一张图。
6. 写完报告即回到 idle，**不要开任何 goal / 自循环 / 长程机制**；本班不设「目标」句式，只做上表职责。

## 代签授权（沿用 2026-11-29 同一份授权，范围同 RUN12 的 DRW-0001 rev1）

操作员 2026-11-29 授权施工班以 `supervisor` 身份给**本沙箱的 DRW-0001 rev1** 写 `confirmation`，只允许这一种签法：

```json
"confirmation": {
  "by": "supervisor",
  "at": "<当前时间，带 +08:00>",
  "drawing_hash": "<工具报出的当前 drawing_hash>",
  "capability_ref": "operator@2026-11-29:RUN12 冷启动复跑授权（RUN12B 为同一授权的门禁注册续跑）；范围仅 F:\\codist_run12 的 DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终审 pass 或开工许可。"
}
```

只有 `full` 报 `E_CONFIRMATION_MISSING` / `E_CONFIRMATION_STALE` 时才补签，`at` 用当前时间，`drawing_hash` 必须等于工具报出的当前值。**绝不许** `by: "operator"`，绝不许代签别的制品，不许把没发生的事写进 `capability_ref`。

## 门禁流程（`gates.log` 只许工具追加）

```bat
cd F:\codist_run12
.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list
.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md
```

- 每次调用后把该次 stdout+stderr 原样另存 `run\calls\<nn>-<短名>.out.txt`（`nn` 从 `01` 起；`00-ledger-verify.out.txt` 已由上一班占位）。不要覆盖旧行、不要手改 `run\gates.log`；入口会自动记 `RUN12B | <命令> | exit=<n>`。
- `full`（第二条命令）最多 **5 次**调用；其它拒绝按 `fix` 改表达最多 **3 轮**；仍不过就停下写清卡点。
- **首轮记账**：第一次 `--stage list` 完成后，把错误码分布写成 `run\first-round.json`，形如 `{"total": <总数>, "codes": {"<CODE>": <条数>}}`，数字必须与 `run\calls\01-*.out.txt` 的原始输出一致。
- `full` 通过后校验器会自己写 `drawings\REGISTRY.json` 与账本 `drawing.validated`；核对 `REGISTRY.json` 确有 `DRW-0001` rev1 与 `drawing_hash`。
- 定稿前刷新两处绑定：`dispatch\DRW-0001\dry-run.md` 的 `drawing_hash:` 与 `at:`（当前值绑定的是候选稿哈希，改稿后会过期；`at` 不得晚于注册时刻），`reviews\DRW-0001.rev1.placeholder.json` 的 `artifact.hash`。

## 本轮要盯的事（只记录，不自行判对错）

- **M9 新判据**：本班终于能让官方门禁进入图纸判据——逐条记下官方门禁报出的每个码、条数、`fix` 原文，以及你按 `fix` 改的是什么表达。
- **M9 教学是否真的帮到你（门禁段）**：`plugins\codist\skills\codist-drawing\SKILL.md`、`codist-flow`、`docs\DRAWING-CODES.md`（尤其 §8.21 与 M9 新增判据）、`docs\WORKER.md`——门禁报错时，教学有没有直接给出「该改成什么形状」；没有的话，缺的是哪一句。逐条写，不虚。
- **负例码 / 入口与 e2e / 步骤三件套**：官方门禁报到的就记原文；只读诊断不算过门。
- **退化信号**：有没有为了过新门把 `ac_verdicts`、负例、case 写成退化形状（全填强断言、全填同一个码、把没跑的写成已跑）。

## 自评审（至少一轮，必须做，且必须评「终态」）

```bat
codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist_run12 -o F:\codist\dispatch\RUN12B\codex-r1.md -
```

先把评审题目写进 `F:\codist\dispatch\RUN12B\review-task-r1.md`：① 图纸是否忠实（scope/AC/pin/负例/e2e）；② `run\gates.log`、`run\calls\*`、`run\first-round.json`、`worker-report.md` 与图纸是否**逐项一致**（调用数、非零数、错误码条数）；③ 注册是否真的发生（`REGISTRY.json` 与账本）；④ 代签是否严格在授权范围内、`capability_ref` 是否与事实一致。P0/P1 修后复审到 pass；P2/P3 记录。

## 完工（这就是派工回执）

写 `F:\codist\dispatch\RUN12B\worker-report.md`，第一行 `STATUS: done`（若卡死则 `STATUS: blocked`，并写清卡点），随后 **≥5 段**：

- 阶段 / 最后一条命令与退出码 / 图纸是否进 `drawings\REGISTRY.json`（rev1 与 `drawing_hash`）；
- 任务数、步骤数、交付物数、AC 数、case 数；
- 门禁调用数 / 非零数（必须与 `run\gates.log` 里 `RUN12B |` 行复算一致）；`full` 尝试次数；首轮错误码与条数（与 `run\first-round.json` 一致）；
- 上面「要盯的事」逐条结论（含 M9 教学在门禁段是否帮到、M9 新判据触发情况、退化信号）；
- 自评审轮次与最终 P0/P1/P2/P3 计数；代签原文与授权范围。

再写 `F:\codist\dispatch\RUN12B\receipt.md`：逐条证据（命令 + 退出码 + 摘要）、改动清单、未能证明的事项。路径统一写 `F:\codist_run12\...`。

完工后不需要等我。
