# 派工：DRW-0002 / T04「字段认领与注册前八问」

> 你是施工 worker。工作区 `F:\codist`（Windows，PowerShell 7）。只做这一件事：按已注册的施工合同完成 **T04**，并逐条交回收据。
> 合同：`drawings/DRW-0002.md` **rev14**，`drawing_hash = 953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`，账本 seq 60，钉 PRD-0001 **rev11**。
> 前置：T01/T02/T03 与 T-R1 修正轮全部复核通过。必读 `dispatch/DRW-0002/T-R1/review.md`（检查器签名变了）与 `T02/review.md` §5。
> 只读参考：`AGENTS.md`、PRD rev11 的 **AC-58 / AC-65 / AC-80**、`docs/DRAWING-CODES.md`、`docs/HANDOFF-SUPERVISOR.md` §9。

## 0. 环境

- Python：`E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。
- 只本地提交、**永不 push**；小步提交（信息带 C 编号）；不重启 DSH。
- **自审基线 = 开工时 `git rev-parse HEAD`**（自己记，写进收据；不要用写死的哈希）。

## 1. 你在造什么

| id | 交付物 | 关键要求 |
|---|---|---|
| D-01 | `src/codist/checklist.py` | 八问固定位置：**属主、错误码、顺序、幂等、锁、配置、确定性、证据**；每问答案必须指到一条 REQ / AC 或一条 DEC；缺问报 `E_CHECKLIST_MISSING`，指不到报 `E_CHECKLIST_DANGLING` |
| D-02 | 字段认领与谓词闭集 | 每个必填字段至少一条 REQ 认领（`E_FIELD_NO_REQUIREMENT`）；`intent` 闭集 `red/green`，`red` 必须带 `expect`；`prerequisite` 闭集 `prd_registered/task_accepted/milestone_confirmed/package_installed`，参数按对象 id 校验，闭集外报 `E_PREREQUISITE_UNKNOWN` |
| D-03 | `dispatch/M1/manual.jsonl` | **12 条待填记录**：本图 10 条 manual AC（AC-02/33/34/37/54/57/58/59/60/61）+ 0001 的 AC-05/07；字段 `ac_id/owner/due/by/at/evidence/status`，`status=open` 即未验证；缺字段或 `due` 过期即拒。**你只建文件与校验格式**，`by/at/evidence` 由督导在 M1 收口轮填（DEC-16） |
| D-04 | `tests/test_contract_checklist.py` + 夹具 | AC-80/AC-58/AC-65 收据：八问缺项、指不到、字段无认领、`intent=yellow`、`prerequisite=task_blocked`、`package_installed` 真/假两态、`manual.jsonl` 缺文件判未验证；夹具 `missing-question.md`、`dangling-decision.md` |

## 2. 步骤

| C | 命令 | 期望退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_contract_checklist` | 0 |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-03 | `{python} -m unittest tests.test_drawing_contract` | 0 |
| C-04 | `{python} -m unittest tests.test_contract_checklist tests.test_drawing_contract` | 0 |

## 3. 写权限

- `authority_of` → `checklist#check`：可写**新建** `src/codist/checklist.py`。
- `created` → `tests/fixtures/declarations/missing-question.md`、`tests/fixtures/declarations/dangling-decision.md`、`dispatch/M1/manual.jsonl`、`tests/test_contract_checklist.py`。
- **禁止**：`src/codist/drawing.py`、`declarations.py`、`ownership.py`、`decision.py`、共享夹具 `tests/support.py` 与 `tests/drawing_support.py`、`prd/**`、`reqdiscuss/**`、`drawings/**`、`ledger/**`、别的任务的文件。
- 合同缺口：写 `dispatch/DRW-0002/T04/proposal-<n>.md`（gap / options / 影响 / 建议），停下等裁。

## 4. 六条硬约束

1. **签名**：检查器统一 `check(block, findings, root)`（T-R1 的 F6 定下的）。`drawing.py` 会按 `(block, findings, root)` 调用，**别改成两参**。
2. **`checklist` 只有声明了才判**：本图 rev14 只有 **T04** 这一条任务带 `declarations.checklist`，其余 9 条没有。若你要求"每个任务都必须有八问"，C-02 立刻红（那是 rev15 才能改的合同问题）。所以：**任务没声明 `checklist` → 不报**；声明了 → 必须八问齐全、每问指到 REQ/AC 或 DEC。DRW-0001 是 `@1`、整张图没有 checklist，必须仍然 `pass`。
3. **旧图不许判红**：`{python} -m codist.drawing check drawings/DRW-0001.md` 必须 `pass`（它的 `prerequisite` 是老格式？先看清 0001 的块，别把 `@1` 图判红；`@1` 上尽量只做只读兼容）。
4. **码名以 `docs/DRAWING-CODES.md` 为准**，不新造；`E_CHECKLIST_*`、`E_FIELD_NO_REQUIREMENT`、`E_PREREQUISITE_UNKNOWN` 已在表里。
5. **`manual.jsonl` 只建形状**：12 条、`status=open`、`by/at/evidence` 留空字符串；**不许替督导填人工判定内容**（DEC-16）。缺字段/过期要能被校验器拒（在测试里用临时副本证）。
6. **收据必须含 `scope_drift` 自审**（基线=开工 HEAD）。

## 5. 自审配方

```powershell
$base = git rev-parse HEAD
git worktree add F:\codist-t04-base $base
git diff $base HEAD > F:\codist-t04-base\t04.diff
cd F:\codist-t04-base
{python} -m codist.scope_drift check --diff t04.diff --drawing drawings/DRW-0002.md --task T04 --root .
git worktree remove F:\codist-t04-base --force
```

期望 0 条。若 `dispatch/M1/manual.jsonl` 被报 `E_SCOPE_DRIFT`，在报告里点名并说明它在 `created` 里。

## 6. 不要顺手做的两件事

- **不要**给 `checklist` 私自加第九问（例如"裁决记录"）——AC-79 的「没有记录时注册被拒」目前仍无机器判据，那是 rev15 的事（issue-inventory #27），不归你。
- **不要**为了让本图过而改 `drawings/**`。

## 7. 交付与报告

- 每完成一条 C：`dispatch/DRW-0002/T04/receipt.md` 追加 `C-xx | 命令 | 退出码 | 输出摘要`。
- 报告：每条 C 的命令/退出码/关键输出；变更文件；提交哈希；`scope_drift` 自审结果（含基线哈希）；`manual.jsonl` 条数与字段；未决/风险；终局 `{python} -m unittest discover -s tests -t .` 的条数（**≥560，0 failures / 0 skip**）。
