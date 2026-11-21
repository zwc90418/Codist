# RUN10 判定：M7 收口后的冷启动复跑（对照 RUN9 / RUN8）

> **结论：RUN10 没有注册，不能据此说“M7 之后有提升”。** 它把“同一教学面的一次重跑”跑完了：
> 首轮 77 条、门禁 7 次 / 非零 2 次、自评审两轮后图纸残余 0/0/0；但 `full` 被
> `E_CONFIRMATION_MISSING` 挡住，按派工书的“被拒即停”停下，注册保持为空。
> **这不是工具退化，是冷启动的“确认/签署”边界没有定义。** 另外，M7 新增的
> `docs/WORKER.md` / `worker/*.md` 不在 04 的读取路径上，RUN10 明确写“本段未读到 M7 增量”——
> 用 04 冷启动测 M7，结构性测不到。

## 1 这次跑成了什么

| 项 | RUN10 |
|---|---|
| 工具 | `c4b6e03`（M7 收口 + 教学门记录绑定修复） |
| 沙箱 / 前缀 | `E:\codist_run10`，run5 的 04 前缀（ledger seq1–4，`last_hash 214263b9…`） |
| 模型 / 提示词 | `gpt-6.1-sol` / high；与 RUN9 同一份 04 提示词，只换工作目录 |
| 图纸 | `@7`，7 任务 / 59 步 / 42 交付物 / 10 REQ / 13 AC / 26 case / 5 入口 / 18 接线 |
| 注册 | **未注册**（`entries=[]`）；`full` exit 2 `E_CONFIRMATION_MISSING` |
| 门禁调用 / 非零 | **7 / 2**（首轮 `--stage list` 2、`full` 2；其余 0） |
| 首轮结构码 | **77**：`E_CHECKLIST_MISSING` 64、`E_STEP_INTENT` 7、`E_ARTIFACT_UNUSED` 4、`E_TRACE_EMPTY` 1、`E_PLACEHOLDER_MISSING` 1 |
| 自评审 | 2 轮：r1 图纸 0/2/3 → r2 图纸 0/0/0；余下 **skill P2=2**（S-01/S-02） |
| 交付 | `dispatch/RUN10/{worker-report,receipt,run.json,codex-r1,codex-r2}.md` + 候选图 `DRW-0001.candidate.md` |

`run.json` 的 `outcome=blocked`、`gate_calls=7`、`gate_nonzero=2`、`first_round=77`，
`evidence` 8 份（gates.log、worker-report、receipt、freeze、两轮评审、候选图、progress）。
M7 教学材料已从“只有计数”改为绑定这份真实记录；`closure check --milestone M7` 复跑
`ok:true / gaps:0`（未重新 `confirm`，seq296 不变）。

## 2 与 RUN9 / RUN8 / RUN4 对照

| 指标 | RUN4（@6） | RUN8（M5C） | RUN9（M6） | **RUN10（M7）** |
|---|---|---|---|---|
| 图纸 schema | `@6` | `@7` | `@7` | `@7` |
| 注册 | rev1 | rev1–rev4 | rev1 | **无** |
| 任务 / 步 | 8 / — | 7 / 58 | 8 / 64 | 7 / 59 |
| 交付物 | — | — | 17 | **42** |
| 入口 / 接线 | — | 7 / 14 | 8 / 27 | 5 / 18 |
| 门禁调用 / 非零 | 52 / 14 | 10 / — | 8 / 3 | **7 / 2** |
| 首轮结构码 | — | **3** | 95（64 checklist） | **77（64 checklist）** |
| 自评审残余 | — | P1=0 / P2=3 | P2=4 | **P2=2（均 skill）** |
| 模型 | gpt-6.1-sol | gpt-6.1-sol | gpt-6.1-sol | gpt-6.1-sol |

读法：

- **摩擦确实降了一点**：95→77、8/3→7/2、评审 P2 4→2。但 64 条
  `E_CHECKLIST_MISSING` 一条没少，降的是 `E_STEP_INTENT`（17→7）和其它杂项；
  这是同一数量级的改善，不是“换了一代”。
- **产物形态变了，不能判好坏**：交付物 17→42、入口 8→5、接线 27→18。
  更细的交付物是好事，但入口/接线覆盖变窄；而且 RUN10 没注册，样本不完整。
- **和 RUN8 的 3 条首轮相比仍差一个数量级**：RUN8 是 M6 之前、没有 64 条 checklist 的时代，
  两者不可直接相减；但“首轮 77 条”说明 04 的冷启动摩擦仍远高于 M5C 时期。

## 3 为什么不能说“M7 带来了提升”

1. **M7 没有改这条路径的可读面**：M7 的产出是 `docs/WORKER.md` 与 `worker/*.md`；
   04 只读 `AGENTS.md`、`skills/codist-drawing`、`codist-router`、遗留 `codist-flow`、
   `docs/DRAWING-CODES.md`，不读 WORKER.md。RUN10 自己写“本段未读到 M7 增量”。
2. **skills 没变**：`git diff f64c9d1~1..c4b6e03 -- skills` 为空；04 的 skill 与 RUN9 同字节。
3. **模型、前缀、提示词都没变**：唯一变量是 `tool/src`（M7 代码）与教学门修复，
   而 `drawing check` 的行为在 M7 没有变。
4. **RUN10 没走完注册**：在 `E_CONFIRMATION_MISSING` 停下，不能与 RUN9 的已注册样本等比。

所以：**RUN10 证明的是“同一教学面在 M7 工具下仍能到 `list=0`、full 只差确认”，
不是“M7 让冷启动变好了”。**

## 4 真实问题（按优先级）

### P1｜冷启动的“确认/签署”没有定义

- `full` 报 `E_CONFIRMATION_MISSING`；契约允许 `confirmation.by=operator`，或
  `supervisor` + 覆盖本图的 `capability_ref`（`drawing_codes` 的 `E_CONFIRMATION_BY_INVALID` 文案）。
- **RUN9 注册 rev1 时是自己以 `supervisor` 身份代签**（`capability_ref` 写“用户 RUN9 明确授权…”）；
  **RUN10 按派工书“被拒即停”停下，没有签**。两次的差别不是工具，是“谁有权签、签不签”。
- 需要操作员/督导定一个边界：
  - **A** 冷启动允许以 `supervisor` 代签（教学写清 `capability_ref` 的授权来源与范围）；
  - **B** 冷启动只到 `full` 前，注册由督导另跑（实验的“产物”到候选图为止）；
  - **C** 另设“实验签署”角色/授权，不混用 supervisor。
- 在定之前，RUN10 的“blocked”不是失败，是**边界未定**；再跑一次仍会在同一处停。

### P2｜两条 skill 教学缺口（RUN10 评审原文 S-01/S-02）

- **S-01**：出图片没有集中指引当前 `@7` 必读判据（负例码并集、case 点名、生产消费顺序、
  `e2e.covers` 精确出口分散在 flow 与码表）。
- **S-02**：评审片没有教“三轴必须由机器事实计算”。
- owner=supervisor/插件维护者，due=下一次冷启动前；不修，下一张冷启动图仍会踩。

### P2｜“被拒即停”仍在测停止规则

- RUN9 报告 §4.4 已登记“应改成预算内迭代”，但 04 提示词没改；RUN10 第一次 `full` 被拒就停，
  没机会补 `confirmation` 再跑。这条不修，冷启动实验测的是“停止规则”，不是工具。

### P3｜M7 教学不在 04 的读取路径

- 见 §3。若以后要用 04 冷启动测 M7/M8，需要把 `WORKER.md` 或 `worker/*.md` 接进
  router/skills 的读取清单；否则只能承认 04 只测“图纸面”。

### P3｜自评审 CLI 在沙箱不可复现

- 指定 `codex exec` 两次因 PowerShell 脚本策略 / `arg0` 临时目录 `拒绝访问` 失败；
  worker 改用独立无历史 agent 代审（同 `gpt-6.1-sol`/high），评审原文已落盘。
- 这不是 `codist/review@2` 机器报告，不能当注册放行；实验的“自评审”协议需要固定入口。

### P3｜陈旧测试（已修）

- `test_next_stage` 在 M7 收口后仍钉“M7 / DRW-0021 / T01”，全量套件因此 1 红；
  已在 `c4b6e03` 改为“M7 收口 → M8 出图”，不是放宽断言。

## 5 本轮已修 / 已改

- 教学门：`rerun.record{path,sha256}` + `codist/run-baseline@2`；计数从绑定 `gates.log`
  逐行复算（`<run_id> | ... | exit=N`，允许 `codes` 尾缀；`ANNOTATION`/其它轮次忽略）；
  astra r2 `pass 0/0/0/0`；`arch check`/`portability` 0；全量 3381 OK（3 skipped）。
- M7 教学基线：从 `dispatch/C10-M7/RUN10.json` 的“全量套件绿灯”改为真实 RUN10
  （`wall_hits=2`，`outcome=blocked`）；`closure check --milestone M7` 复跑 0 gaps。
- 陈旧 `test_next_stage` 更新为 M8 出图事实。
- 未改：`docs/teaching/M7.json` 的 `milestone.closed` 事件（seq296 不重写）、
  `dispatch/C10-M7/RUN10.json`（保留为历史形状记录）、PRD/ARCH/图纸。

## 6 建议的下一步

**A（建议）先定“谁签”再决定是否 RUN10b。** 不定义签署边界，重跑只会重复 `E_CONFIRMATION_MISSING`。
定完后二选一：

- **A1**：允许 supervisor 代签 + 明确授权来源 → RUN10b 应能注册，才能与 RUN9 做“已注册”对比；
- **A2**：冷启动只到候选图，注册由督导另跑 → 接受 RUN10 为 blocked 基线，实验结论只到“图纸面”。

无论选哪条，先补 S-01/S-02 与“被拒即停→预算内迭代”两条教学；否则下一次仍会在同一处摩擦。
