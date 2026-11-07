# M5 D0 报告：PRD-0001 rev22 独立评审记录（REQ-78/79/80/81）

日期：2026-11-07 · 解释器 `py -3.12`（3.12）· 命令前设 `PYTHONPATH=<repo>/src`

## 0 结论

**完成。** 评审记录已落 `reviews/PRD-0001.rev22.review.json`（`codist/prd-review@1`），
`artifact.hash = 82003cb6fdc931402b3ea2f7d29ce8431cd28e5fc82e1197a854c4171216e1de`。

- `dispatch/M5/D0/validate.py` → **FINDINGS: 0**（exit 0）。
- 交叉复核：`py -3.12 -m codist.evaluate --record reviews/PRD-0001.rev22.review.json` → exit 0；
  直接调用注册口的 `evaluate._record_findings` → **0 findings / 0 fit_warnings / 0 pending**。
- **未注册、未 `git add/commit`**；未改 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、
  `src/**`、`tests/**`、`reqdiscuss/**`、`docs/**`。
- 时点：`blind_extraction.at = 2026-11-07T18:45:22+08:00`；rev22 当时未注册
  （`prd_is_registered=False`，`registration_at=None`），满足 REQ-81「评审早于注册」。

## 1 事实基线（自己复跑）

| 项 | 派工值 | 复跑值 | 结论 |
|---|---|---|---|
| PRD revision | 22 | 22 | 一致 |
| REQ / AC | 107 / 131 | 107 / 131 | 一致 |
| 机器块 hash | `82003cb6…` | `82003cb6fdc931402b3ea2f7d29ce8431cd28e5fc82e1197a854c4171216e1de` | 一致 |
| `confirmation.digest` | `1fd5189e…` | `1fd5189e1f133ed4d28775bf921b7a51b4d7f43452c446be0efa243281cf9d74` | 一致 |
| 账本 | 183 | `ledger/current.jsonl` 183 行；`ledger verify --full` 0 | 一致 |
| `prd check` | 0（11 warning） | 0；11 条 `E_AC_UNREACHABLE`（与派工基线条数一致） | 一致 |
| `arch check` | 0 | `arch check arch/ARCH-0001.md` 0 | 一致 |
| `impact check` | 0 | 0（`PRD-0001.rev21__ARCH-0001.rev7.json`，none） | 一致 |
| `milestones check` | 0 | **2** `E_MS_PRD_MISMATCH /prd` | **偏差，见 §1.1** |
| `plan --check` | 0 | **2** `E_PROGRESS_STALE` | **偏差，见 §1.1** |
| rev22 已注册 | 否 | 否（`prd/REGISTRY.json` 最后一条是 rev21） | 一致 |

### 1.1 两条偏差：rev22 未注册的派生面

派工 §1 写「`arch check` / `milestones check` / `plan --check` / `impact check` 全 0」。
实际复跑 `arch` / `impact` 为 0，但：

- `milestones check docs/MILESTONES.draft.md` → `E_MS_PRD_MISMATCH`：里程碑机器块仍钉
  `PRD-0001 rev21`（`e3570cc6…`），而正文已升 rev22（hash 未变、rev 变了）。
- `plan --check` → `E_PROGRESS_STALE`：`docs/PROGRESS.md` 由 rev21 派生。

这两条是「PRD 先升 rev22、注册后置」的必然派生面，不是本记录的缺陷；本轮的硬边界
不允许改 `prd/**`、`docs/**`，因此**照实记录、未修**。rev22 注册并重钉里程碑 /
重生成 PROGRESS 后应转 0。见 §6 待裁决 1。

## 2 校验器

`dispatch/M5/D0/validate.py` 直接调用四个机器判据：

```python
review_record_atomicity(record, atomicity_candidates(requirements))
review_record_arch_fit(record, [r["req_id"] for r in requirements])
review_record_capabilities(record, evaluate._produced(drawings))
review_record_blind_extraction(record, registered=False)
```

> 一处与派工 §4 的偏差：`atomicity_candidates` 实际定义在 `prd_duplicates.py`
> （`checklist.py` 只提供四个 `review_record_*`），因此 `validate.py` 从
> `codist.prd_duplicates` 导入它。判定函数与语义未变。

最终输出（`dispatch/M5/D0/validate.out`）：

```text
prd: PRD-0001 rev22 hash=82003cb6fdc931402b3ea2f7d29ce8431cd28e5fc82e1197a854c4171216e1de
record: reviews/PRD-0001.rev22.review.json
requirements: 107  acceptance: 131
drawings: 13  produced: ['codist.dispatch', 'codist.flow_model', 'codist.note']
atomicity_candidates: 102  verdicts: 107
FINDINGS: 0
```

`validate.py` 额外跑了 `novice_choice` / `minimal_mode`（`architecture_novice` 见 §3.5），
因为注册口的 `review_gate_architecture` 会判它。

## 3 记录内容

### 3.1 `atomicity.candidates[]`（REQ-78）

- 候选 **102** 条（`atomicity_candidates(107 REQ)`），记录覆盖 102 条，缺 0、多 0。
- 结论分布：**split 75 / keep 27 / merge 0**。
- 75 条 split 全部带 `owner:"supervisor"` + `due:"M6"`；27 条 keep 只写 reason。
- M5 六条新 REQ 中：REQ-102 `split`；REQ-103/105/106/107 `keep`；REQ-104 **不是候选**
  （单锚点、单 AC、无并列长句），不强行编一条。
- 出处：`dispatch/M5/D0/codex-r4.md`（逐条 reason 引用 AC 编号）。

### 3.2 `architecture.verdicts[]`（REQ-79）

- **107 条 REQ 每条一行，缺 0 条**（REQ-01…REQ-107）。
- 结论：**fit 107 / rejected 0**；每条至少 1 个 `R1…R22`，无闭集外编号。
- rule 覆盖：R3（30）、R14（30）、R4（27）、R22（23）、R15（19）、R11/R20（18）等，
  22 个规则都有引用；`fit_warnings`（模块/层/码引用）为 0。
- 出处：`codex-r2.md`（REQ-01…REQ-54，54 条）+ `codex-r3.md`（REQ-55…REQ-107，53 条）。
  记录里的 `rules/conclusion` 逐条取自这两份输出；逐条 reason 留在 r2/r3 以便复核。

### 3.3 `capabilities[]`（REQ-80）

`produced` 由 13 张已注册图的 `evaluate._produced(drawings)` 对账，只有 3 个：

| 能力 | disposition | producer（真实图纸/任务） | ref |
|---|---|---|---|
| `codist.dispatch` | infrastructure | DRW-0011/T03 | REQ-09 |
| `codist.flow_model` | infrastructure | DRW-0011/T01、T02 | REQ-06 |
| `codist.note` | infrastructure | DRW-0011/T04 | REQ-10 |

三条都是 `infrastructure`，带 `owner:"supervisor"` 与理由；不新增 REQ，也不冒充新需求。
其余 12 张图没有被 `_produced` 索引到任何能力 id——这是图纸侧索引的事实，不是评审漏列
（见 §6 待裁决 4）。

### 3.4 `blind_extraction`（REQ-81）

**second 的出处**：`dispatch/M5/D0/codex-r1.md`。该轮 codex 进程的 cwd 是
`dispatch/M5/D0/blind/`，目录里**只有** `coldstart-gaps.md` 一份副本（11 个 `##` 锚点
与 65 行原草稿；#09–#11 是后来追加的 3 节）。没有喂 PRD，也没有喂首次抽取结果。

- second 抽到 8 条：`#02、#03、#04、#06、#07、#09、#10、#11`；并在 `notes` 里显式说明
  **没有**抽取 `#01、#05、#08`（#01 是问题清单、#05 是延期、#08 是明确不做）。
- first 按派工 §3.2 从 PRD 原文填：`#01/#03→REQ-102`、`#06→REQ-107`、`#07→REQ-106`、
  `#09→REQ-103`、`#10→REQ-104`、`#11→REQ-105`，statement 逐字未改。
- `diff` 由 `prd_duplicates.extraction_diff(first, second)` **复算后**写入，9 条：

| anchor | kind | disposition | 说明 |
|---|---|---|---|
| #01 | missed | kept | 漏抽 next/预检；首次抽取已落 REQ-102 |
| #02 | extra | out_of_scope | D1 复用优先当前判 out_of_scope，不新增 |
| #03 | misread | kept | 与 REQ-102 同义、措辞不同 |
| #04 | extra | out_of_scope | D3 替换留痕当前判 out_of_scope，不新增 |
| #06 | misread | kept | 与 REQ-107 同义、措辞不同 |
| #07 | misread | kept | second 读成 M5 八项总范围，first 落 REQ-106；保留 first（见 §6 待裁决 3） |
| #09 | misread | kept | 与 REQ-103 同义 |
| #10 | misread | kept | 与 REQ-104 同义 |
| #11 | misread | kept | 与 REQ-105 同义 |

处置分布：`kept 7 / out_of_scope 2 / fixed 0 / merged 0 / added 0`，全部在闭集内；
`independence_declared:true`，`reviewer.read_prd:false`、`read_first_extraction:false`。

> 为什么 `read_prd:false`：这份记录只有 `second` 来自盲进程；`first` 与 `diff` 的处置
> 由评审者读 PRD 后填。盲进程与架构评审是**两次独立的 codex exec**，没有共用会话。

### 3.5 `architecture_novice`（REQ-89）

按 `arch_review.py` 补：`mode:"standard"`、5 个领域问题（scale/concurrency/integration/
deploy/future）、推荐 `modular-monolith`、备选 `monolith`、成本卡三段、`unknown_answer:false`、
`high_tier:[]`。内容沿用 rev17 记录里操作员已确认的项目级答案（工具形态未变），
`novice_choice`/`minimal_mode` 均 0 findings。

## 4 codex 轮次

| 轮 | 落盘时刻（本地） | 结论 | 产出 |
|---|---|---|---|
| r1 盲抽取 | 18:32:55 | 8 条需求；显式漏抽 #01/#05/#08 | `codex-r1.md` |
| r2 架构契合 1 | 18:35:41 | REQ-01…REQ-54，54 条，全 fit | `codex-r2.md` |
| r3 架构契合 2 | 18:37:37 | REQ-55…REQ-107，53 条，全 fit | `codex-r3.md` |
| r4 原子性 | 18:43:24 | 102 条候选：split 75 / keep 27 | `codex-r4.md` |

命令（四轮同一形状；r1 的 cwd 是隔离目录）：

```text
Get-Content dispatch/M5/D0/codex-r1-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <repo>/dispatch/M5/D0/blind --skip-git-repo-check -o <repo>/dispatch/M5/D0/codex-r1.md -
Get-Content dispatch/M5/D0/codex-r2-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <repo> --skip-git-repo-check -o <repo>/dispatch/M5/D0/codex-r2.md -
Get-Content dispatch/M5/D0/codex-r3-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <repo> --skip-git-repo-check -o <repo>/dispatch/M5/D0/codex-r3.md -
Get-Content dispatch/M5/D0/codex-r4-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <repo> --skip-git-repo-check -o <repo>/dispatch/M5/D0/codex-r4.md -
```

任务文件生成时刻：r1 18:31:48；r2/r3/r4 18:33:45。四轮顺序执行，每轮在上一轮落盘后起；
`-s read-only`、`--skip-git-repo-check`（隔离目录不是 git 仓库）。

## 5 边界自检

- `git status` 只多出 `reviews/PRD-0001.rev22.review.json` 与 `dispatch/M5/D0/**`；
  `prd/PRD-0001.md`（18:28:58）、`arch/ARCH-0001.md`（16:28:33）、
  `ledger/current.jsonl`（16:28:42）的 mtime 都早于本会话，未被我写。
- 账本仍 183；无 `prd.registered`/`drawing.validated` 新事件；无 `git add/commit`。
- 记录是 UTF-8 无 BOM、LF；无机器绝对路径；无 `TODO/待定/未处置/pending` 字样。
- 只读 codex 没有写任何文件（四轮的 `-o` 输出由 CLI 写，均在 `dispatch/M5/D0/`）。

## 6 待督导裁决项

1. **rev22 注册序列**：先注册 rev22，再重钉 `docs/MILESTONES.draft.md`（PRD pin 21→22）
   并重生成 `docs/PROGRESS.md`；否则 `milestones check` / `plan --check` 会一直退 2。
   本记录 `at=2026-11-07T18:45:22+08:00`，注册必须晚于它。
2. **rev21 的历史评审债**：`reviews/PRD-0001.rev21.review.json` 仍不存在（只有 placeholder）。
   rev22 的记录不能倒填给 rev21；REQ-81 的时间关系只对 rev22 成立。rev21 是否需要在 M6
   补一条「事后不可补票」的处置记录，请督导裁决。
3. **#07 的锚点归因**：盲抽取把 #07 读成「M5 八项总范围」，首次抽取把它窄化到
   REQ-106（`claims init --write` 一条）。记录取 `kept` 保留首次归因，但 #07 的文本
   同时覆盖 `next/init/统一入口/confirm/影响候选` 等其余五项；是否要把 #07 的
   `source_refs` 扩到多条 REQ（或把 REQ-106 改成 M5 总范围）需要督导裁决，本轮不改 PRD。
4. **capabilities 的覆盖口径**：`_produced` 只从已注册图的 `tasks[].produces[]` 取值，
   13 张图里只有 DRW-0011 登记了 3 个模块。若督导认为其余 12 张图的模块也应进
   能力清单，需要在图纸侧补 `produces[]`（本轮不改 `drawings/**`），不能靠评审记录补。
5. **`#02`/`#04` 的判定口径**：当前 `coverage.json` 判二者 `out_of_scope`（rev21 退回了
   六处 AC 收紧，留待 M5 实现一起落）；R1 收据 §5 曾把二者记为 `prd→REQ-92/REQ-62`。
   本记录按**当前机器可读的 coverage.json** 处置为 `out_of_scope`。若督导认为应以
   R1 收据为准，需要改 `reqdiscuss/codist/coverage.json`（本轮无写权）。
