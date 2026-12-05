# DRW-0016 / T10 + T11（合批）：PRD 六问与 delta 档位 + ARCH 双线 / 里程碑反模式 / 图纸四问

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

T10 与 T11 同批：两者都往同一个 `src/codist/review_rubric.py` 与 `review_checks.py` 里加题面与判定，
分两轮会反复改同一批常量。逐任务仍各写收据与证据目录。

| 任务 | 认领 | 依赖 |
|---|---|---|
| T10 | AC-157（REQ-132，PRD baseline 六问）、AC-158（REQ-133，delta 档位与出口） | T08/T09 已交付（三轴、`review@2`、input 绑定/coverage） |
| T11 | AC-159/160/161（REQ-134/135/136，ARCH 双线、里程碑四反模式、图纸四问） | T08/T09 |

## 一、现状（我实测，2026-11-14 18:20）

| 证据 | 命令 | 现状 |
|---|---|---|
| C-01(T10) | `py -m unittest tests.review_rubric.prd_baseline.probe` | **红（期望）**：`tests.review_rubric` 不存在 |
| C-02(T10) | `py -m unittest tests.test_m6_review.PrdBaseline` | **红**：类不存在 |
| C-03(T10) | `py -m unittest tests.test_m6_review.PrdDelta` | **红**：类不存在 |
| C-01(T11) | `py -m unittest tests.review_rubric.arch_macro.probe` | **红（期望）**：同上级包不存在 |
| C-02(T11) | `py -m unittest tests.test_m6_review.ArchReview` | **红**：类不存在 |
| C-03(T11) | `py -m unittest tests.test_m6_review.MilestoneReview` | **红**：类不存在 |
| C-04(T11) | `py -m unittest tests.test_m6_review.DrawingReview` | **红**：类不存在 |
| 模块 | — | `src/codist/review_rubric.py` 不存在 |

T08/T09 落地后可复用：`review_model`（三轴）、`review_schema`（`@2`、`finding()`）、
`review_checks`（`bind_inputs`/coverage）、`review_store`（按 `(kind,id,rev)` 取字节与哈希）。
**先读它们的真实签名再接线**，不要平行造第二套。

## 二、要做的事

### T10

1. **`src/codist/review_rubric.py`（新）**：PRD baseline **六问**，每问固定 id + 固定码 + 证据要求
   （证据必须能指到**锚点**或 **REQ**）：
   ① 锚点是否被正确理解；② 讨论里没澄清就被写进需求；③ 锚点之间"理所应当"却被遗漏的需求；
   ④ 该合并/拆分/去重的需求；⑤ 前后矛盾；⑥ 空泛到不可工程化/不可验证。
   六问缺一问即拒；finding 无锚点/REQ 证据即拒；声称"遗漏"但机器候选集里没有 → 降级或拒。
2. **PRD delta**：机器先算**五档**（仅架构完成 / 里程碑已确认 / 已出图未开工 / 已开工 / 已完工），
   再按档位校验**合法出口**：架构必须改→只能改架构；里程碑受影响→必须调里程碑；
   图纸受影响→图纸升版；已完工代码受影响→最高优先级解决冲突。
   delta 报告缺 `diff` 段即拒；档位与账本不符即拒；出口与档位不匹配即拒；
   **删除/废除 REQ 必须给图纸 / 已实现代码 / ARCH 组件三处下游处置**，缺一处即拒。
3. **`src/codist/review_checks.py`**：加 PRD 评审的证据解析（`finding.evidence` 解析到锚点/REQ id）与
   档位/出口判定；判定读注册事实与账本，时钟从参数进。
4. **`tests/review_rubric/prd_baseline/probe.py`**：永久红收据（`expect_exit=1`）。
   先真实调用，再**无条件** `self.fail(...)`，失败信息逐字
   `test_c1 期待六问缺一问被拒，review_rubric#prd_baseline 尚未实现，AC-157/c1`。
5. **`tests/test_m6_review.py`** 加 `PrdBaseline`（c1…c4：六问缺一被拒、finding 无证据被拒、
   伪遗漏降级、六问齐全放行）与 `PrdDelta`（c1…c5：缺 diff 段、删 REQ 缺三处处置、档位不符、
   出口不匹配、合法 delta 放行）。

### T11

6. **ARCH 评审双线**：`macro` / `micro` 独立判，`coverage.lines` 两条都必须有；缺一条即拒；
   双线结论不一致却给单一结论即拒；**遗漏候选集**由机器先算（REQ 无组件承载 / 组件无层归属 /
   技术项缺决定 / 入口无生产者），评审逐条判级，候选集里的缺口未逐条判级即拒；
   `fundamental`（架构根本性不成立）必须 `fail` + `fundamental`，**禁止降成 P2 债**，只能 operator 决策。
7. **里程碑评审**：baseline 四类反模式各给固定码（不该一起实现 / 先后顺序反了 / 无递进导致架构散 /
   会导致返工或大量无效工作）；`to_state` 必须能被收口证明（**只读判定**：用 `closure_model` 的
   评估函数算出 gap，**不许跑 `codist.closure check`**，它会写真实账本）；delta 必须给结构化
   `drawing_advice[]`（图 id / task / 动作 / 理由 = 图纸被动升版的最小改动）；
   插入/重排必须给理由 + 重写 `after` 边 + 下游重确认（下游有图则落 impact 记录）。
8. **图纸评审四问**：① 是否遵循当前 milestone 与 ARCH；② 任务需求能否真正解决、接线层怎么验证；
   ③ 每条 AC 的验证是否可靠、判不了时是否给替代验证；④ 任务划分（顺序、单任务预算）是否合理。
   `ac_verdicts` 必须覆盖**全部 AC**，`weak`/`unverifiable` 必须给替代验证方式；
   无实现沙箱（N4）时**只判声明完整性与可解析性，不得要求 AST/运行证据**；存量 `@6` 图记债不回溯判红。
9. **`tests/review_rubric/arch_macro/probe.py`**：永久红收据，退 1，失败信息逐字
   `test_c1 期待 coverage 缺 macro 被拒，review_rubric#arch_macro 尚未实现，AC-159/c1`。
10. **`tests/test_m6_review.py`** 加 `ArchReview`（c1…c5）、`MilestoneReview`（c1…c5）、
    `DrawingReview`（c1…c5），逐条对应上表判据。

## 三、硬规矩

1. 只写：`src/codist/review_rubric.py`（新）、`src/codist/review_checks.py`、
   `src/codist/review_model.py` / `review_schema.py`（若题面要加字段）、
   `tests/review_rubric/`、`tests/test_m6_review.py`、`tests/fixtures/`（新夹具）、
   `dispatch/DRW-0016/T10*/`、`T11/`。
2. 不碰 `prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、`reviews/`、`skills/`。
3. 不 Git（不 add/commit/reset/checkout/clean）。
4. 不伪造证据；`gates.log` 只许命令/工具追加（`out=` + sha256、`ANNOTATION` 不写精确时刻）。
5. **不许 skipTest、空断言、`assertTrue(True)`；不许改既有测试**（`ReviewEntry`/`ReviewAxes`/
   `ReviewReport`/`ReviewInput` 必须继续绿）。
6. 题面里的每个码都要带可执行的 `fix`；码表只在一处定义（`review_rubric` 里一张表），
   不许 CLI 层另写一份。新增码不要求改 `drawing_codes`（评审域码不属图纸域），但**不许**把码塞进
   `src/codist/codes.py` 的 PRD 闭集。
7. 报告只能在评审产物落盘后写；`report.md` 首行 `STATUS: done`。
8. 判定路径不许 `datetime.now()`；档位/反模式/证据判定都要能用夹具复现。

## 四、要读的文件

- `drawings/DRW-0016.md`（rev4）T10/T11：`deliverables` 的 `shape`、`steps`、`done_when.fail`、`must_not`。
- `reqdiscuss/codist/2026-11-11-m6-review.md` §「PRD 评审：baseline 六问」§「PRD 评审：delta、影响面与档位出口」
  §「ARCH 评审：宏观与微观双线」§「里程碑评审：反模式与图纸最小改动」§「图纸评审：四问与逐 AC 可验证性」。
- `prd/PRD-0001.md` 的 AC-157…AC-161 原文（cases 命令逐字）。
- `src/codist/closure_model.py`（`to_state` 可证性用它的只读评估）、`src/codist/impact.py`（影响面/档位）。

## 五、证据

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8

:: T10 -> dispatch/DRW-0016/T10/run/
py -m unittest tests.review_rubric.prd_baseline.probe        > run/01-prd-baseline-probe.out 2>&1   :: 期望 exit 1
py -m unittest tests.test_m6_review.PrdBaseline -v           > run/02-prd-baseline.out 2>&1
py -m unittest tests.test_m6_review.PrdDelta -v              > run/03-prd-delta.out 2>&1

:: T11 -> dispatch/DRW-0016/T11/run/
py -m unittest tests.review_rubric.arch_macro.probe          > run/01-arch-macro-probe.out 2>&1     :: 期望 exit 1
py -m unittest tests.test_m6_review.ArchReview -v            > run/02-arch-review.out 2>&1
py -m unittest tests.test_m6_review.MilestoneReview -v       > run/03-milestone-review.out 2>&1
py -m unittest tests.test_m6_review.DrawingReview -v         > run/04-drawing-review.out 2>&1
```

合批的门（`dispatch/DRW-0016/T10-T11/run/`）：

```bat
py -m unittest discover -s tests -t .                > run/90-unittest-all.out 2>&1
py -m codist.plan --check                            > run/91-plan.out 2>&1
py -m codist.claims check                            > run/92-claims.out 2>&1
py -m codist.drawing registry rebuild --check        > run/93-registry.out 2>&1
py -m codist.drawing check drawings/DRW-0016.md      > run/94-drawing16.out 2>&1
py -m codist.prd check prd/PRD-0001.md               > run/95-prd.out 2>&1
py -m codist.review_debt check                       > run/96-review-debt.out 2>&1
py -m codist.doctor --skills                         > run/97-doctor.out 2>&1
```

口径：两条探针**期望 exit 1**；其余全 exit 0。全量基线见上一轮（`Ran 2777` / `OK`），写实际数字。
**不许对真实仓库根跑 `codist.closure check`**。

## 六、自评审（必须）

`review-task-r1.md`：让评审者只读审查——①六问/四反模式/四问是否各给固定码与证据要求，
有没有"只判一侧"；②五档与出口是不是从账本事实算，而不是报告自证；③`fundamental` 是否真被禁止降成 P2 债；
④图纸评审是否真的**没有**要求 AST/运行证据（N4），`ac_verdicts` 是否覆盖全部 AC；
⑤两条探针是否"先真实调用再无条件 fail"且消息逐字一致；⑥有没有改既有测试。
**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/DRW-0016/T10-T11/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/T10-T11/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0。

## 七、回执

- `dispatch/DRW-0016/T10/receipt.md`：逐条命令 → 退出码 → AC-157/AC-158 的哪条 case；
  **六问码表**（id / 码 / 证据要求）；五档推导依据与出口对照表。
- `dispatch/DRW-0016/T11/receipt.md`：逐条命令 → 退出码 → AC-159/160/161 的哪条 case；
  ARCH 双线 coverage、遗漏候选集逐条判级、图纸四问的替代验证清单。
- 两份 `report.md`（各首行 `STATUS: done`）：结论、证据表、评审计数、已知边界。
- 全部写完后发一条：
  `py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0016/T10+T11 done: dispatch/DRW-0016/T10/report.md, T11/report.md"`
