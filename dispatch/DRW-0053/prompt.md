# 派工：出第六张图 DRW-0053（M10A：发布卫生，REQ-198 ↔ AC-224）

你是本班施工 worker。模型 codex `gpt-6.2-sol`，effort high，工作区 `F:\codist`。

## 本班职责

产出 **DRW-0053 的候选正本与候选 JSON**，让 `codist.drawing check --stage list` 全绿，然后交回执。
**本任务只出图**：不建 LICENSE/CHANGELOG，不删任何文件，不改 `src/`、`tests/`、`docs/`。

## 边界（违反即整轮作废）

1. 只许新建/修改：`dispatch/DRW-0053/**`、`run/m11/**`、`drawings/DRW-0053.rev1.json`。
2. 禁止修改：`src/**`、`tests/**`、`ledger/**`、`arch/**`、`prd/**`、`docs/**`、`reviews/**`、`drawings/` 下任何**已存在**的文件、`.codist/**`、仓根任何文件（**包括不许删 `.tmp-*` / `.log`**）、Git 写操作。
3. 禁止写账本；只准跑 `codist.drawing check --stage list`。
4. 不把机器路径、盘符、凭据写进产物；不造事件类型、不改 AC/REQ 的 id 或 case 名。

## 范围（唯一）

PRD rev51 的 **REQ-198** 与 **AC-224**。四个 case（逐字照抄）：

```
c1 {python} -m unittest tests.test_m10_hygiene.Hygiene.test_release_files_present
c2 {python} -m unittest tests.test_m10_hygiene.Hygiene.test_progress_recognizes_closed
c3 {python} -m unittest tests.test_m10_hygiene.Hygiene.test_root_clean
c4 {python} -m unittest tests.test_m10_hygiene.Hygiene.test_q6_four_commits_precede_first_drawing_registration
```

4 个名字逐字出现在某步 `expect`；测试模块 `tests/test_m10_hygiene.py`、类 `Hygiene`、4 个方法（由本图用例任务创建）。

## 背景（先读，别猜）

1. `drawings/DRW-0049.md`（rev14）——格式样板；`run/m11/build_drw0049.py` 或 `run/m10/build_drw0048.py`——生成器样板。
2. `src/codist/drawing.py` —— 校验器即规格。
3. `arch/ARCH-0001.md`（rev56）——模块 id / 层 / 层间边。
4. **现状事实（我实测过，别重复"发现"）**：
   - `LICENSE`、`CHANGELOG.md` 在仓根**都不存在**；`README.md` 里**没有** `doctor --preflight` 字样；
   - 仓根已有 `.tmp-prd-bump/`、`.tmp-review-temp/`、`.m5-d2-full1..7.log`、`.baseline-m6fix.log`、`.baseline-round5.log` 等残留（c3 要清，但**本图不删**，只画"怎么清、清哪些、清完怎么验"）；
   - `docs/PROGRESS.md` 是里程碑表（含"状态"列，现有 `已注册` / `未出图`），c2 要让它**从 `docs/closure/<M>.json` 派生**"已收口"，不许手写状态；
   - AC-224 c4 点名的四个提交 `511a7d14`（M9 收口：`docs/closure/M9.json` 等）、`11ced7f9`（账本）、`87e85b7c`（src+tests）、`542d4bb3`（dispatch 证据）**都已存在**，用 `git cat-file -t` 实测 type=commit；用例要用 `git show --stat` 核**标题与实际路径**，不许新造提交、不许在测试里写 git。
5. **AC-224 的性质**：c1–c3 是"发布卫生"的**可复核判据**（文件存在、内容要点、仓根干净），c4 是**历史事实核对**（"首图注册前督导已完成 Q6 四批，不由施工 worker 补做"）。图里**不许**出现"我已经补做/我已经提交"的表述。

## 行数硬约束（实测）

- **不许碰**：`ledger_core` 1070（满）、`ledger_shapes` 580（满）、`supervisor.py` 400（满）、`supervisor_loop` 400（满）。
- **不准为了让用例绿而改 `docs/PROGRESS.md` 的手写状态列**：c2 要求的是"派生"，图里必须写清派生来源与失败文案。
- 前端检查（LICENSE/CHANGELOG/README）落在一个**新模块**（≤400 行、挂既有层、走 `planned → existing`）；清理与 PROGRESS 派生各一个面。图里写清每个被写文件预计变化后行数。

## 已经由督导定死的方向（可细化，不许推翻）

1. **c1 发布文件**：`LICENSE`（要有具体许可类型与年份/权利人占位规则）、`CHANGELOG.md`（要有本轮条目格式）、`README` 的**快速上手**必须含 `doctor --preflight` 命令；判据要能指出"缺哪一项、差哪一句"。
2. **c2 PROGRESS 派生**：已收口的里程碑由 `docs/closure/<M>.json` 存在性 + 收口事件派生；手写"已注册"不得覆盖"已收口"；派生失败要给明确文案。
3. **c3 仓根干净**：只清**仓根**的 `.tmp-*` 目录与 `*.log` 文件（递归进子目录属于另一个面，本图不做）；临时产物一律落 `run/`；用例要给出"清完前后"的判定口径（列清单 vs 断言空集）。
4. **c4 四批核对**：逐条 `git show --stat <hash>`，核标题与实际路径是否与 AC 原文一致（`docs/closure/M9.json`、`ledger/current.jsonl`、`src/codist/closure.py` 与 `tests/test_closure_replay_basis.py`、`dispatch/DRW-0045/T01/report.md`）；**不用 M10 注册批次代替**。

## 任务切分（照这个来）

- **T01 发布三件套**（c1）：新模块 + LICENSE/CHANGELOG/README 的判据
- **T02 PROGRESS 派生**（c2）
- **T03 仓根清理**（c3）：清单与判定口径（不执行删除）
- **T04 Q6 四批核对**（c4）：`git show --stat` 的核对判据
- **T05 用例**：新建 `tests/test_m10_hygiene.py`（类 `Hygiene`，4 个方法逐字），依赖 T01–T04

## 硬门清单

1. `authority_of` 非空、跨任务唯一、被 wiring 的 `to` 消费。
2. 4/4 case 名出现在某步 `expect`。
3. 被写模块预计行数写清且不超额度；新模块 ≤400 且写层。
4. `created` / `modified`（带 `reason`）/ `writes` 与实际一致（LICENSE/CHANGELOG/README 要进写集，且写明"由谁在哪个任务里创建"）。
5. `traces.ac_refs` 覆盖 `AC-224`；`scope.req_refs` 覆盖 `REQ-198`。
6. `wiring` 无隐含边；跨任务权威消费写 `resolution_by`（有序）。
7. `prd` 钉 `rev 51` + `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7`；`architecture` 钉 `ARCH-0001` rev56 + `ccdb6250351d35d692faeffae1de8762749ff3ce075d127e412966cf25eaaac2`。
8. schema `codist/drawing@7`、`revision` 1、`drawing_id` `DRW-0053`。
9. 不改层白名单、不加层、不删 ADR。

## 证据命令

```
py -X utf8 -m codist.drawing check --stage list dispatch/DRW-0053/draft/DRAW-0053.md
py -X utf8 -m codist.drawing check --stage list --json dispatch/DRW-0053/draft/DRAW-0053.md   # findings 为 []
```

## 自评审

```
py -X utf8 scripts/review.py --prompt-file <你的评审提示> --out dispatch/DRW-0053/astra-r1.md --model gpt-6.2-astra --effort high --timeout 1800 --repo F:\codist
```

评审只读 `dispatch/DRW-0053/`、`drawings/DRW-0049.md`、`src/codist/drawing.py`、PRD 的 REQ-198/AC-224，判：范围、5 任务切分、4 case 全覆盖、写集与额度、有没有把"历史事实核对"伪造成"补做"。P0/P1 修完再复审；评审落盘前不许写 `report.md`。

## 回执

`dispatch/DRW-0053/report.md`：①结论 ②改了哪些文件 ③证据命令与退出码 ④自评审结论 ⑤交给督导的动作清单。

不要写"目标"句式，不要开宿主 Goal，写完回执即回 idle。
