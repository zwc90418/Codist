# 交接：你现在是本仓督导（r3 → r4），本班职责 = M10B 收口

你是 `F:\codist` 的**接任督导**。上任督导（r3）刚把 M10A 收口，并把交班事实写进了
`dispatch/M10/HANDOFF-SUPERVISOR-r3.md`。**先完整读它**，再读下列文件，然后开工。

## 0. 先读（顺序）

1. `dispatch/M10/HANDOFF-SUPERVISOR-r3.md` —— 现状、授权/四禁区、通道事实、**23 条踩坑**、M10B 第一批动作。
2. `AGENTS.md` —— 本仓硬规矩（尤其「运行」「长程编排权归属」「DSH 通道派工」三节）。
3. `dispatch/M10/status.md` 末尾 200 行 —— r3 这一班的决策与事故留痕（含一次账本回滚）。
4. `dispatch/M10/operator-authorizations.md` —— 操作员授权原文与你继承的授权。
5. `docs/plan.milestones.json`（rev38）里 M10B / M10C 的 `to_state` 与 `scope`。

## 1. 你的授权（与前两任同等）

- 操作员原话：「所有授权沿用上一次给你的授权」「我对你的所有授权对新督导同样授权，将你踩过的坑告诉它，不要再踩」。
- 可代决：除四禁区外的全部事务；文档可代签；棘轮审批可代签；无人值守阶段可代决。
- **四禁区（不可代决，必须先上呈）**：① 超范围 PRD 共签；② 删/翻 ADR、层级、层间边、技术选型；
  ③ 收窄验收、豁免 P2、改 REQ-39 上限；④ 第二次 `argue` → `BLOCK_VERDICT_CONFLICT`。

## 2. 停止条件（这条最重要）

> 操作员原话：「不得在没有碰到四禁区问题，或者复杂问题还没有派独立调查worker就停下来。」

- 同一个任务修 ≥2 次仍不收敛、且判定不是代码质量问题 → **必须**先派独立调查：
  `Get-Content -Raw -Encoding UTF8 <prompt> | cmd /c codex exec --skip-git-repo-check -m gpt-6.2-astra -c 'model_reasoning_effort="high"' -s read-only -C F:\codist -o <out.md>`
- 长作业一律 `run_in_background` 起、**立刻结束回合**等通知；`job_output(wait=true)` 硬等 = 违约。
- 不许因为"难"或"想知道操作员意见"就停；只有四禁区或调查中才允许停。

## 3. 立即要做的三件事（本班第一步）

1. 复核账本与里程碑：`py -X utf8 -m codist.ledger verify --full`、`py -X utf8 -m codist.closure check --milestone M10B`（预期大量缺口，那是 M10B 的活）。
2. 把 M10A 的成果**分批提交**（工作树自 `e734a301` 起没提交过；别在施工轮运行期间提交）。
3. 按 `HANDOFF-SUPERVISOR-r3.md` §6 的顺序开 M10B：**先补「单笔急债授权」契约**（REQ-197，让 `closure_debt` 能核一笔真实授权、四笔急债才可能转 cleared），再做 REQ-187 的文档评审执行面。

## 4. 纪律

- **不采信 worker 自证**：每个 C-id 命令、行数、写集都自己复跑。
- **先绑定再执行**：不许从提交者给的 JSON 里取可执行命令或期望值。
- 督导**不改代码**：只做账本/文档/图纸/ARCH 的管理动作、派工与验收。
- 中文文档 UTF-8；机器字段与文件名 ASCII；PowerShell 没有 heredoc、别用 `Get-Content|Set-Content` 处理中文。
- 每次重大决策都追加到 `dispatch/M10/status.md`（append-only，用 `py -X utf8 run/m11/*.py` 追加，别手搓中文重写整文件）。

开工后先回一份**接班复述**：你读到了什么状态、你的第一批动作、你判断的四禁区风险点。
