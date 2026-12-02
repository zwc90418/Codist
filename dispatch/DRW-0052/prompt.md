# 派工：出第五张图 DRW-0052（M10A：收口逐条对账到期债，REQ-197 ↔ AC-223）

你是本班施工 worker。模型 codex `gpt-6.2-sol`，effort high，工作区 `F:\codist`。

## 本班职责

产出 **DRW-0052 的候选正本与候选 JSON**，让 `codist.drawing check --stage list` 全绿，然后交回执。
**本任务只出图，不写生产代码**：不实现任何命令，不写测试，不改 `src/`、`tests/`、`docs/`。

## 边界（违反即整轮作废）

1. 只许新建/修改：`dispatch/DRW-0052/**`、`run/m11/**`、`drawings/DRW-0052.rev1.json`。
2. 禁止修改：`src/**`、`tests/**`、`ledger/**`、`arch/**`、`prd/**`、`docs/**`、`reviews/**`、`drawings/` 下任何**已存在**的文件、`.codist/**`、Git 写操作。
3. 禁止写账本；只准跑 `codist.drawing check --stage list`。
4. 不把机器路径、盘符、凭据写进产物；不造事件类型、不改 AC/REQ 的 id 或 case 名。

## 范围（唯一）

PRD rev51 的 **REQ-197** 与 **AC-223**。
AC-223 四个 case 命令（逐字照抄，`{python}` 占位）：

```
c1 {python} -m unittest tests.test_m10_debt.DebtClearance.test_prd_check_green_at_close
c2 {python} -m unittest tests.test_m10_debt.DebtClearance.test_each_due_debt_disposed
c3 {python} -m unittest tests.test_m10_debt.DebtClearance.test_batch_due_shift_rejected
c4 {python} -m unittest tests.test_m10_debt.DebtClearance.test_four_urgent_debts_require_separate_settlement
```

4 个名字逐字出现在某步 `expect`；测试模块 `tests/test_m10_debt.py`、类 `DebtClearance`、4 个方法（由本图用例任务创建）。

## 背景（先读，别猜）

1. `drawings/DRW-0049.md`（rev14）——格式样板；`run/m11/build_drw0049.py` 或 `run/m10/build_drw0048.py`——生成器样板。
2. `src/codist/drawing.py` —— 校验器即规格。
3. `arch/ARCH-0001.md`（rev56）——模块 id / 层 / 层间边 / `existing`。
4. **现状事实（我实测过）**：
   - **没有** `codist.debt` 这一级命令；债相关实现散在 `src/codist/debt_due.py`（183 行）、`src/codist/run_debt.py`（353 行）、`src/codist/review_debt.py`（1985 行）；
   - `reviews/REVIEW-DEBT.json` 是 46 条占位的账（REQ-187：**不改不重跑**，c2 只校验 `due` 格式）；
   - PRD 契约基线在 `docs/prd-contract-baseline.json`；ARCH 的"三张例外表"要从 `arch/ARCH-0001.md` 机器块里找（先确认是哪三张，再在图里点名——**不许猜**）；
   - `prd check` 入口在 `src/codist/prd.py`（`main` 在 655 行）。
5. **AC-223 的性质**：c1/c2/c4 是"**对账判据**"，不是"把债标成已清"。图里**绝不能**出现"这些债已清偿"的断言；只能断言"缺证据不销账""批量改 due 被拒""四条紧急债各自要独立授权+理由+到期目标""获准顺延 ≠ 清偿"。真实清偿发生在收口时由督导按证据落账，不在本图的测试里伪造。

## 行数硬约束（实测）

- **不许碰**：`ledger_core` 1070（满）、`ledger_shapes` 580（满）、`supervisor.py` 400（满）、`supervisor_loop` 400（满）。
- 未进基线、上限 400：`debt_due` 183、`run_debt` 353、`prd` 见上、`supervisor_queue` 367、`supervisor_wake` 398（只剩 2 行）。
- 已在基线、额度 +200：`review_debt` 1985。
- 新模块 ≤400 行、挂**既有层**、走 `planned → existing`。图里写清每个被写文件预计变化后行数。

## 已经由督导定死的方向（可细化，不许推翻）

1. **c1 收口日绿灯**：`prd check` 必须在 M10 收口日退出 0，并**分别**核对 PRD 契约基线（`docs/prd-contract-baseline.json`）与 ARCH 三张例外表；图里要写清"绿灯"的判据是"两部分各自无缺口"，而不是"整体 exit 0 就算"。
2. **c2 逐条处置**：每一条到期债只有三种合法终态——**清偿证据 / REQ-185 性质豁免 / REQ-188 裁决**；缺任一项不得销账（这是 `must_not` 与用例断言的核心）。46 条占位只校验 `due` 格式。
3. **c3 批量顺延拒绝**：一次改多条 `due` 的写入必须被**拒绝**（不是警告），错误码与 fix 文案要说清"逐条"。
4. **c4 四条紧急债单列**：AC-40/43/46/47 各自要操作员授权串、理由、M10 到期目标；**获准顺延不是清偿**，收口时仍要真实证据或独立的性质豁免，缺任一项或只有一般裁决 → 不销账。

## 任务切分（照这个来）

- **T01 收口日绿灯**（c1）：两类判据分别核对
- **T02 逐条处置闸**（c2）：三终态 + 缺证据不销账
- **T03 批量顺延拒绝**（c3）
- **T04 四条紧急债单列**（c4）：授权串 / 理由 / M10 到期目标
- **T05 用例**：新建 `tests/test_m10_debt.py`（类 `DebtClearance`，4 个方法逐字），依赖 T01–T04

## 硬门清单

1. `authority_of` 非空、跨任务唯一、被 wiring 的 `to` 消费；`to` 只能是 `entrypoint:EP-xx` 或本图 authority。
2. 4/4 case 名出现在某步 `expect`。
3. 被写模块预计行数写清且不超额度；新模块 ≤400 且写层。
4. `created` / `modified`（带 `reason`）/ `writes` 与实际一致。
5. `traces.ac_refs` 覆盖 `AC-223`；`scope.req_refs` 覆盖 `REQ-197`。
6. `wiring` 无隐含边；跨任务权威消费写 `resolution_by`（有序）。
7. `prd` 钉 `rev 51` + `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7`；`architecture` 钉 `ARCH-0001` rev56 + `ccdb6250351d35d692faeffae1de8762749ff3ce075d127e412966cf25eaaac2`。
8. schema `codist/drawing@7`、`revision` 1、`drawing_id` `DRW-0052`。
9. 不改层白名单、不加层、不删 ADR；不碰 `reviews/REVIEW-DEBT.json` 的内容。

## 证据命令

```
py -X utf8 -m codist.drawing check --stage list dispatch/DRW-0052/draft/DRAW-0052.md
py -X utf8 -m codist.drawing check --stage list --json dispatch/DRW-0052/draft/DRAW-0052.md   # findings 为 []
```

## 自评审

```
py -X utf8 scripts/review.py --prompt-file <你的评审提示> --out dispatch/DRW-0052/astra-r1.md --model gpt-6.2-astra --effort high --timeout 1800 --repo F:\codist
```

评审只读 `dispatch/DRW-0052/`、`drawings/DRW-0049.md`、`src/codist/drawing.py`、PRD 的 REQ-197/AC-223，判：范围、5 任务切分、4 case 全覆盖、写集与行数额度、**有没有把"对账判据"伪造成"已清偿"**。P0/P1 修完再复审；评审落盘前不许写 `report.md`。

## 回执

`dispatch/DRW-0052/report.md`：①结论 ②改了哪些文件 ③证据命令与退出码 ④自评审结论 ⑤交给督导的动作清单。

不要写"目标"句式，不要开宿主 Goal，写完回执即回 idle。
