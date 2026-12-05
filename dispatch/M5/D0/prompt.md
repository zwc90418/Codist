# M5 D0 派工：PRD-0001 rev22 独立评审记录（REQ-78/79/80/81）

> 本轮只产出**一份评审记录**，不做任何施工、不注册、不提交 Git、不改 PRD/ARCH/图纸。
> 产物：`reviews/PRD-0001.rev22.review.json`（`codist/prd-review@1`）＋ `dispatch/M5/D0/report.md` ＋ codex 收据。
> 为什么是 rev22：REQ-81 要求独立评审记录**早于该 PRD 版本注册**；rev21 注册时只有占位（评审机器化顺延 M6），
> 事后补的记录时间关系不成立。督导已把 PRD 重落为 **rev22（机器块与 rev21 逐字相同）**，让「先评审、后注册」合法成立。

## 1 事实基线（先自己复跑）

- `prd/PRD-0001.md` 现在是 **rev22**，`prd check` 退 0（只剩 11 条既有 `E_AC_UNREACHABLE` warning）。
- rev22 机器块 hash（**评审记录的 `artifact.hash` 必须是它**）：
  `82003cb6fdc931402b3ea2f7d29ce8431cd28e5fc82e1197a854c4171216e1de`
- 内容：**107 REQ / 131 AC**，与 rev21 相同；`confirmation.digest = 1fd5189e…`。
- 账本 183；`arch check` / `milestones check` / `plan --check` / `impact check` 全 0。
- rev22 尚未注册（这是本轮的时点条件：评审先落，注册后做）。

## 2 机器判据（必须逐条满足；这是唯一的"完成"标准）

先读这三处，不要凭猜：

- `src/codist/checklist.py` 的 `review_record_atomicity` / `review_record_arch_fit` /
  `review_record_capabilities` / `review_record_blind_extraction`（字段与闭集全在这里）；
- `src/codist/prd_consistency.py::independent_extraction_issues`（REQ-81 的时点、独立声明、diff 复算）；
- `reviews/PRD-0001.rev17.review.json`（历史样例；结构较旧，只作参考，**不要照抄它的字段名**）。

记录形状（当前代码要的那一版）：

| 段 | 要求 |
|---|---|
| `schema` | `codist/prd-review@1` |
| `artifact` | `{kind:"prd", id:"PRD-0001", rev:22, hash:"82003cb6…"}` |
| `reviewer` | `{by:"codex", read_prd:false, read_first_extraction:false}`（独立抽取那一次 codex 进程**没读过 PRD、也没读首次抽取**，见 §4） |
| `atomicity.candidates[]` | 覆盖 `checklist.atomicity_candidates(prd.requirements)` 的**每一条**；`{req_id, conclusion: split/merge/keep, reason}`；`split`/`merge` 另带 `owner`+`due` |
| `architecture.verdicts[]` | **107 条 REQ 每条一行**：`{req_id, rules:[R1..R22 至少 1 个], conclusion: fit/rejected}`；`rejected` 必须 `changed:true` 或 `debt{owner,due}` |
| `capabilities[]` | 只列**已注册图纸真的在产**的能力（用 `evaluate._produced(drawings)` 对账）；`disposition` ∈ `new_req/merge/infrastructure`；列表里出现但无人生产的会被 `E_DELIVERABLE_NO_REQ` 拒 |
| `blind_extraction` | `{schema:"codist/blind-extraction@1", at, extractions:{first,second}, diff:[…], independence_declared:true}`；`diff` 必须与 `prd_duplicates.extraction_diff(first, second)` **逐条相等**；`disposition` 取闭集；`at` 用真实复核时点（带时区），必须早于 rev22 注册 |
| `architecture_novice` | 若判据要求（`novice_choice`/`minimal_mode`），按 `arch_review.py` 补 |

## 3 独立评审怎么真做（不许自填结论）

1. **盲抽取**：起一个 **codex 只读进程**（`gpt-6-astra` / `high`），只喂
   `reqdiscuss/codist/2026-11-07-coldstart-gaps.md` 的 11 个 `##` 锚点（#01–#11）与文中"65 行草稿"，
   **不喂 PRD、不喂首次抽取结果**；让它按锚点输出"它抽到的需求条目"（JSON）。
   这就是 `extractions.second`。
2. `extractions.first` = 首次抽取（督导已做的那一版）：PRD 里 REQ-102…107 的 statement 原文 + 锚点归属。
   你从 `prd/PRD-0001.md` 读出来填，不要改一个字。
3. 差异 `diff[]`：用 `prd_duplicates.extraction_diff(first, second)` 算出差异，逐条给
   `{anchor, kind, disposition, note}`；`disposition` 只能是 `EXTRACTION_DISPOSITIONS` 里的值，
   `note` 要能解释"漏抽/多抽/误读/一致"。**先算再写，不要手搓**。
4. **架构契合与原子性**：另起 codex 只读评审（可以同一个会话、但明确告诉它"现在开始读 PRD 做架构判定"），
   让它按 `AGENTS.md` 的 R1–R22 对**每条 REQ** 给 rule 编号与结论；它给的判断就是 `architecture.verdicts`。
   原子性候选的 `split/merge/keep` 结论同样由它给（候选清单用 `atomicity_candidates` 生成后交给它）。
5. 所有 codex 轮次存 `dispatch/M5/D0/codex-r<N>.md`；记录里的每条判断都要能在某轮 codex 输出里找到出处。

## 4 校验器（先写它，再迭代记录）

写 `dispatch/M5/D0/validate.py`：加载 `prd/PRD-0001.md` 机器块与
`reviews/PRD-0001.rev22.review.json`，直接调用：

```python
from codist.checklist import (atomicity_candidates, review_record_atomicity,
                              review_record_arch_fit, review_record_capabilities,
                              review_record_blind_extraction)
```
- `atomicity_candidates(block["requirements"])` → `review_record_atomicity(record, cands)`
- `review_record_arch_fit(record, [r["req_id"] for r in block["requirements"]])`
- `review_record_capabilities(record, produced)`（`produced` 用 `codist.evaluate._produced(drawings)`；
  drawings 从 `drawings/*.md` 的机器块读）
- `review_record_blind_extraction(record, registered=False)`（注册前；注册后由督导复跑 registered=True）

打印 findings；**0 findings 才算完成**。每次改记录都重跑，把输出贴进 report。

## 5 硬边界

1. 只写：`reviews/PRD-0001.rev22.review.json` 与 `dispatch/M5/D0/**`。
2. 不改 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`src/**`、`tests/**`；不 `git add/commit`；不注册。
3. 不伪造：不让"同一个读过 PRD 的进程"冒充盲抽取；不把样例记录改个 hash 交差；不写"未处置/待定/TODO"。
4. codex 只读（`-s read-only`）；每轮结果先落盘再写下一步。
5. 若判据要求的事实你无法真实取得（例如某条 REQ 找不到规则归属），停下写 `dispatch/M5/D0/blocked.md`，不要编。

## 6 汇报（`dispatch/M5/D0/report.md`）

- 记录路径与 `artifact.hash`；`validate.py` 的最终输出（0 findings）。
- `atomicity` 候选条数与结论分布；`architecture.verdicts` 107 条覆盖确认（缺 0 条）；
  `capabilities` 每条的 producer；`blind_extraction` 的 second 抽取出处与 diff 处置。
- codex 每轮：命令、时间、轮次结论、产出文件。
- 待督导裁决项（没有写"无"）。
- 最后写 `dispatch/M5/D0/DONE.md`：一句话结论 + 未决项。
