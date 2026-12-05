# 派工：出图 DRW-0054（repair：让常驻督导能自动派工——四层原因）

你是本班施工 worker。模型 codex `gpt-6.2-sol`，effort high，工作区 `F:\codist`。

## 本班职责

产出 **DRW-0054 的候选正本与候选 JSON**，让 `codist.drawing check --stage list` 全绿，然后交回执。
**只出图**：不实现任何修复，不改 `src/`、`tests/`、`docs/`、`run/`。

## 边界（违反即整轮作废）

1. 只许新建/修改：`dispatch/DRW-0054/**`、`run/m11/**`（你的生成脚本）、`drawings/DRW-0054.rev1.json`。
2. 禁止修改：`src/**`、`tests/**`、`ledger/**`、`arch/**`、`prd/**`、`docs/**`、`run/**`、`reviews/**`、`drawings/` 下任何**已存在**的文件、`.codist/**`、Git 写操作。
3. 禁止写账本；只准跑 `codist.drawing check --stage list`。
4. 不造事件类型、不改 REQ/AC 的 id 或用例名。

## 范围（唯一来源）

**先读** `dispatch/M10/investigation-dispatch-r1.md`（我复核过的独立调查，逐条带 `文件:行`）。它给出四层原因与最小修法，本图就是把它们变成可施工的任务。范围对应**既有合同**，不要新造需求：

| 任务 | 修的层 | 合同（已存在，逐字引用即可） |
|---|---|---|
| T01 | 清单生产者（正常派工的第一道死结） | `REQ-159`、`REQ-192/AC-218` |
| T02 | 受保护路径扫描 + 临时目录创建侧迁出仓库 | `REQ-192/AC-218`、`REQ-159` |
| T03 | `propose_pending` 之后缺的恢复链路（裁决→终态处置→下一步） | `REQ-149`、`REQ-174/AC-200`、`REQ-178` |
| T04 | 常驻督导接上定向重派（把已有 `worker run --dispatch-target` 用起来） | `REQ-190/AC-216` |
| T05 | 诊断项：pin 不匹配的分离诊断、`budget.json` BOM 的可执行报错 | `REQ-149`、`REQ-192/AC-218` |

（REQ 的原文在 `prd/PRD-0001.md`，AC 的 `criterion` 与 case 命令也以它为准，**逐字**。）

## 背景（先读，别猜）

1. `drawings/DRW-0049.md`（**rev18**）——格式样板（`codist/drawing@7`），注意它最近几版怎么用 `EP-*`、`W-*`、`e2e`/`negative` 与 `shared-by-design`。
2. `run/m11/build_drw0049.py` 或 `run/m10/build_drw0048.py`——生成器样板。
3. `src/codist/drawing.py` + `drawing_checks.py` —— 校验器即规格，硬门以它为准。
4. `arch/ARCH-0001.md`（**rev56**）——模块 id、层、层间边。本图**不许改层白名单、不许新增层**；新模块必须挂既有层并走 `planned → existing`。
5. 现状事实（调查已核实，别重复"发现"）：
   - `worker run --dispatch-target` **已存在**（`worker.py:438`），会读重派清单、`judge_redispatch`、收敛守卫；常驻 `_launch` 调 `worker.prepare` 时**不传目标**（`supervisor_wake.py:185`）。
   - `propose_pending` 停是**设计**（`REQ-174/AC-200`），缺的是"这次终态 + 这次合法裁决 + 下一步允许动作"的接线：`_tick` 会重放旧 `dispatch.ended` 并再次停机（`supervisor_wake.py:173`）。
   - `code_bundle.build_bundle` 在生产目录**零调用方**（`code_bundle.py:118`）；宿主评审在 `review_channel.py:1332/1385` 直接找清单 → 干净任务必 `E_FIELD_MISSING`。
   - `_protected` 只豁免**顶层 `run/`**（`worker.py:35/50`）；仓外 TEMP 已由 `doctor._temp_check` 实测、`worker._prepare` 接上，缺的是**创建侧**把残余临时目录迁出仓库（`channel_adapter.py:286`）。
   - `run/supervisor/budget.json` 的 BOM 是**人工重写**引入的；正式写者原子且无 BOM，`_load` 严格解码——保留严格，只把报错做成可执行诊断。

## 行数硬约束（实测，写进图的预计行数里，别自己审批额度）

- **不许碰**：`ledger_core` 1104/1170、`ledger_shapes` 580/**580 已满**、`supervisor.py` 400/**400 已满**、`supervisor_loop` 400/**400 已满**。
- 未进基线、上限 400：`supervisor_wake` 398（**只剩 2 行**）、`supervisor_queue` 367、`worker` 见基线、`review_channel` 见基线、`code_bundle` 见基线、`doctor` 见基线、`channel_adapter` 见基线、`ratchet_inputs` 335、`arch` 182、`arch_headroom` 202。
- 已在基线、额度 +200 的文件可按"预计变化后行数"声明，但**不许在图纸里写"已获批准"**——额度由督导在施工前记 `ratchet.allocated`。
- 优先新模块（≤400 行、挂既有层、`planned → existing`），别把逻辑硬塞进只剩 2 行的 `supervisor_wake`。

## 硬门清单（不满足我会退）

1. 每个 `authority_of` 非空、**跨任务唯一**、且都被某条 wiring 的 `to` 消费；`to` 只能是 `entrypoint:EP-xx` 或本图声明过的 authority。
2. 每条 wiring 的 `e2e` 与 `negative` 必须**真能跑**：命令里的测试方法必须真实存在（`tests/` 里已有的可以引用；新建的要在对应任务的 `declarations.created` 里声明，且**方法名写成实现阶段会创建的名字**——校验器只在文件已存在时才做 AST 核对，请用"模块级命令 + 方法名写进 step 的 expect"这一套路避免假绿）。
3. `traces.ac_refs` 覆盖你引用到的 AC；`scope.req_refs` 覆盖你引用到的 REQ。
4. `prd` 钉 `rev 51` + `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7`；`architecture` 钉 `ARCH-0001` **rev 56** + `ccdb6250351d35d692faeffae1de8762749ff3ce075d127e412966cf25eaaac2`。
5. schema `codist/drawing@7`、`revision` 1、`drawing_id` `DRW-0054`。
6. 每个任务 `intent` 只能 `red`/`green`；`must_not` ≤ 5 条。
7. **不许**把"看起来像修法其实放宽判据"的选项写进图（调查 §5 已列：扩 `dispatch/**` 错误白名单、关 TLS 校验、`changed=declared`、缺清单退回评裸文件、把 `propose_pending` 当成功、无条件再写 `task.activated` 解锁）。

## 里程碑与前置（这条要你自己判断并在回执里说清）

- 目标里程碑：**M10A 的 repair 图**（当前 `codist.next` 在 dispatch 阶段、M10A 未收口）。
- 任务 `prerequisite` 用 `prd_registered(PRD-0001,51)` + `milestone_confirmed(M10A)`；如果校验器要求别的形状，按校验器来，并在回执里说明你改了什么、为什么。
- 若你判断"这张图必须先收口 M10A 才能注册"，**不要硬凑**：停下写 `blocked.md`，写清是哪条门、缺什么。

## 证据命令

```
py -X utf8 -m codist.drawing check --stage list dispatch/DRW-0054/draft/DRAW-0054.md
py -X utf8 -m codist.drawing check --stage list --json dispatch/DRW-0054/draft/DRAW-0054.md   # findings 为 []
```

（`PYTHONPATH=src`；`py -X utf8`，不要裸 `python`。）

## 自评审

```
py -X utf8 scripts/review.py --prompt-file <你的评审提示> --out dispatch/DRW-0054/astra-r1.md --model gpt-6.2-astra --effort high --timeout 1800 --repo F:\codist
```

评审只读 `dispatch/DRW-0054/`、`dispatch/M10/investigation-dispatch-r1.md`、`drawings/DRW-0049.md`、`src/codist/drawing.py` 与 PRD 相关 REQ/AC，判：五任务切分是否落地调查的最小修法、接线与反例是否真实、有没有悄悄放宽判据、行数是否超额度。P0/P1 修完再复审；**评审落盘前不许写 `report.md`**。

## 回执

`dispatch/DRW-0054/report.md`：①结论 ②改了哪些文件 ③证据命令与退出码 ④自评审结论（轮次/P0/P1/怎么修）⑤交给督导的动作清单（要登记的 hash、要记的额度、里程碑前置的结论）。

不要写"目标"句式，不要开宿主 Goal，写完回执即回 idle。
