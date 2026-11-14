# 只读自评审（r1）：DRW-0016 / T10 + T11

你是**只读评审者**。不要修改任何文件，不要跑测试套件（会挂死），不要 Git。
只读代码、收据与测试，按下面的判据逐条核对，产出 P0/P1/P2 清单（没有就写“无”）。

## 背景

本批（T10 + T11）往同一组模块里加了四类评审题面：

- `src/codist/review_rubric.py`（新，domain，纯判定）：唯一码表 `RULES`（38 个
  `E_RUBRIC_*` 码，每个都带可执行 `fix`）、PRD baseline 六问、PRD delta 五档与出口、
  ARCH 双线、里程碑四反模式、图纸四问。
- `src/codist/review_checks.py`（增量，service）：机器事实——PRD 遗漏候选集、delta
  档位（读账本 stage）与影响面（读注册图纸/计划/ARCH）、ARCH 四类遗漏候选、
  里程碑 `to_state` 可证性（只读 `closure_model.l0_closure`）、图纸 AC 集合。
  既有 `bind_inputs` / `coverage` / `stale` 不动。
- `src/codist/review_schema.py`（增量）：`@2` 报告新增**可选** `rubric` 段（容器级
  形状）与 `coverage.lines`（macro/micro 容器级形状 + 稳定排序）；未登记字段仍拒。
- `tests/review_rubric/prd_baseline/probe.py`、`tests/review_rubric/arch_macro/probe.py`
  （永久红收据，期望 exit 1）。
- `tests/test_m6_review.py` 追加 `PrdBaseline`（c1…c4）、`PrdDelta`（c1…c5）、
  `ArchReview`（c1…c5）、`MilestoneReview`（c1…c5）、`DrawingReview`（c1…c5）。
- 收据：`dispatch/DRW-0016/T10/receipt.md`、`dispatch/DRW-0016/T11/receipt.md`；
  证据：`dispatch/DRW-0016/T10/run/`、`T11/run/`、`T10-T11/run/`（含 `gates.log`）。

要求原文见 `drawings/DRW-0016.md` 的 T10/T11（`deliverables.shape`、`steps`、
`done_when.fail`、`must_not`）与 `reqdiscuss/codist/2026-11-11-m6-review.md`
§「PRD 评审：baseline 六问」…§「图纸评审：四问与逐 AC 可验证性」；
AC 原文见 `prd/PRD-0001.md` 的 AC-157…AC-161。

## 必须逐条回答的六项

1. **题面固定码与证据要求**：六问（`PRD_BASELINE_QUESTIONS`）、四反模式
   （`MILESTONE_PATTERNS`）、四问（`DRAWING_QUESTIONS`）是否各自给了固定 id + 固定码
   + 证据要求？有没有“只判一侧”的塌缩（例如 ARCH 双线被合成单一结论、`arch_macro`
   顺手判了 micro、里程碑四个反模式只判一个、图纸四问只判 AC）？
2. **档位/出口是否从账本事实算**：五档是否由 `review_checks.prd_delta_level` 从
   `review_model.stage`（账本 + 注册表）算出、报告只作被核对的声明？影响面是否读
   已注册图纸/计划/ARCH，而不是报告自证？`required_exits` 是否拒绝“已开工只给
   改架构”这类低估？
3. **`fundamental` 是否真被禁止降成 P2 债**：`_check_fundamental` 是否要求
   `conclusion=fail` + `severity=P0` + `fundamental:true` + operator 决策，且对
   P2/P3 无条件拒？有没有“pass-with-notes 就把 fundamental 记成债也算通过”的缝？
4. **图纸评审是否真的没有要求 AST/运行证据（N4）**：`sandbox=False` 时是否只判声明
   完整性与可解析性？`ac_verdicts` 是否覆盖**全部** AC（AC 集合是否从图纸 `scope`
   读而不是报告声明）？`weak`/`unverifiable` 是否必须给替代验证？`@6` 存量是否只
   记债不回溯判红？
5. **两条探针**：`tests/review_rubric/*/probe.py` 是否“先真实调用、再无条件
   `self.fail(...)`”？失败信息是否与图里的 `expect` 逐字一致（
   `test_c1 期待六问缺一问被拒，review_rubric#prd_baseline 尚未实现，AC-157/c1`、
   `test_c1 期待 coverage 缺 macro 被拒，review_rubric#arch_macro 尚未实现，AC-159/c1`）？
   有没有把探针写成会转绿的回归？
6. **有没有改既有测试**：`tests/test_m6_review.py` 里 `ReviewEntry` / `ReviewAxes` /
   `ReviewReport` / `ReviewInput` 四组是否原样保留、仍可满足（只读判断：新增的导入、
   模块级 helper 与追加类之外，这四组的方法体与断言有没有被改动）？既有
   `review_checks.bind_inputs` / `review_schema.validate_report` 的既有语义有没有被
   改坏（`@1` 仍只读拒、未登记字段仍拒、coverage 四个面仍必填）？

## 额外要核的边界（有则报，无则写“无”）

- `review_checks.milestone_to_state` 只读：不得调用 `codist.closure check`、不得
  import `subprocess`；`to_state` 可证性只看 L0 覆盖是否清零。
- 码表只在一处：新增 `E_RUBRIC_*` 只在 `review_rubric.RULES` 定义；不得塞进
  `src/codist/codes.py` 的 PRD 闭集，也不得在 CLI 层另写一份。
- 判定路径不得取墙钟（`datetime.now` / `time.time`）：`review_rubric` 与新增
  `review_checks` 函数是否可注入/无时钟？
- 报告里声称的“测试逐条覆盖 AC case”是否与测试方法名对得上（`test_c1…test_c5`）。

## 输出格式

```
VERDICT: <pass | pass-with-notes | fail>
P0: <n> 条
P1: <n> 条
P2: <n> 条

## P0
- <path>:<line> — <问题> — <为什么是 P0> — <怎么改>

## P1
...
## P2
...
## 逐项核对
1. ...（对应上面六项，逐条给结论）
```

只读：不要写文件、不要跑测试、不要 Git。行号以你读到的文件为准。
