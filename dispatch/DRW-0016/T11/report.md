STATUS: done

# DRW-0016 / T11 报告：ARCH 双线 + 里程碑四反模式 + 图纸四问

任务：T11（AC-159 / REQ-134、AC-160 / REQ-135、AC-161 / REQ-136）。依赖 T08/T09。
交付物：`src/codist/review_rubric.py`（ARCH/里程碑/图纸题面与码）、
`src/codist/review_checks.py`（候选集、to_state 可证性、AC 集合与读取缺口）、
`src/codist/review_schema.py`（`coverage.lines` 容器级形状）、
`tests/review_rubric/arch_macro/probe.py`、`tests/test_m6_review.py` 的
`ArchReview` / `MilestoneReview` / `DrawingReview`（各 c1…c5）、
`dispatch/DRW-0016/T11/receipt.md`。

## 1. 结论

- **ARCH 双线独立判**：`arch_macro` / `arch_micro` 各自只判自己那条线；
  `coverage.lines` 两条都必须有且各写固定关注点与可解析证据；双线结论不一致却给单一
  结论 → 拒（除非有 `lines_disagreement` + operator 裁决）。遗漏候选集机器先算
  （REQ 无组件 / 组件无层 / 技术项缺决定 / 入口无生产者），逐条判级缺一条即拒；
  集外“遗漏”降 P2。`fundamental` 必须 `fail` + P0 + `fundamental:true` + operator
  决策，**禁止降成 P2 债**（固定码 `E_RUBRIC_ARCH_FUNDAMENTAL` 在唯一码表里）。
- **里程碑**：四反模式各有固定码，命中无码 / 未命中却有码都拒；`to_state` 用
  `closure_model.l0_closure` **只读**算 gap（不跑 `codist.closure check`，无
  `subprocess`）；delta 必须给结构化 `drawing_advice[]`；插入/重排要理由 + 重写
  `after` + 下游重确认（下游有图时还要 impact 记录）。事实读不到返回结构化
  `problems[]`（code/path/fix）。
- **图纸四问**：`ac_verdicts` 覆盖图纸 `scope.ac_refs` 全部 AC；`weak/unverifiable`
  必须给替代验证；无实现沙箱（N4）只判声明完整性与可解析性，`requires=ast|runtime`
  或“AST/运行证据”措辞即拒；模块的层/组件归属必须与 ARCH 一致；产品快照
  `codist/drawing-json@1` 版本不可确定 → fail-closed；明确的 `@6` 图只记 P2 债，
  不回溯判红。

## 2. 证据表（最终证据 = `*r4`）

| 命令 | 退出 | 证据 | 对应 |
|---|---|---|---|
| `py -m unittest tests.review_rubric.arch_macro.probe` | **1（期望）** | `T11/run/01r4-arch-macro-probe.out` | AC-159/c1 红色收据（失败在 `self.fail(RECEIPT)`，文案逐字一致） |
| `py -m unittest tests.test_m6_review.ArchReview -v` | 0 | `T11/run/02r4-arch-review.out` | AC-159/c1…c5 |
| `py -m unittest tests.test_m6_review.MilestoneReview -v` | 0 | `T11/run/03r4-milestone-review.out` | AC-160/c1…c5 |
| `py -m unittest tests.test_m6_review.DrawingReview -v` | 0 | `T11/run/04r4-drawing-review.out` | AC-161/c1…c5 |
| `py -m unittest discover -s tests -t .` | 0 | `T10-T11/run/90r4-unittest-all.out` | 全量 **Ran 2813 / OK** |
| `py -m codist.plan --check` | 0 | `T10-T11/run/91r4-plan.out` | 计划门 |
| `py -m codist.claims check` | 0 | `T10-T11/run/92r4-claims.out` | 认领门 |
| `py -m codist.drawing registry rebuild --check` | 0 | `T10-T11/run/93r4-registry.out` | 注册投影门 |
| `py -m codist.drawing check drawings/DRW-0016.md` | 0 | `T10-T11/run/94r4-drawing16.out` | 图纸静态门 |
| `py -m codist.prd check prd/PRD-0001.md` | 0 | `T10-T11/run/95r4-prd.out` | PRD 门 |
| `py -m codist.review_debt check` | 0 | `T10-T11/run/96r4-review-debt.out` | 评审债门 |
| `py -m codist.doctor --skills` | 0 | `T10-T11/run/97r4-doctor.out` | skill/命令门 |

`gates.log` 每行带 `out=` 与按落盘字节重算的 sha256；`ANNOTATION` 说明
`01…04`、`*r2`、`*r3` 是中间轮、`*r4` 是最终证据（不写精确时刻）。`90r3` 的 exit=1
是在 r3 修复写盘过程中跑的（`inspect.getsource` 读到移位后的函数），已在 `ANNOTATION`
里说明并不作为证据。

## 3. 评审计数（只读 reviewer，4 轮）

| 轮 | 文件 | P0 | P1 | P2 | 结论 |
|---|---|---|---|---|---|
| r1 | `T10-T11/codex-r1.md` | 0 | 6 | 3 | fail |
| r2 | `T10-T11/codex-r2.md` | 0 | 2 | 2 | fail |
| r3 | `T10-T11/codex-r3.md` | 0 | 1 | 0 | fail |
| r4 | `T10-T11/codex-r4.md` | 0 | 0 | 0 | **pass-with-notes** |

r4 notes 只涉及“既有测试原样性无法用 Git 证明”（评审者只读、不用 Git）：本 worker
只追加（新 import 一行、模块级 helper、五个新类），四个既有测试类的方法体与断言未
编辑，且在 2813 条全量测试里继续绿。

## 4. 已知边界

- `to_state` 只证 **L0 覆盖**（REQ 被图纸 scope 覆盖、AC 被任务 traces 认领）；
  L1 执行面归收口（T01/T12）。判定路径不 import `subprocess`、不跑
  `codist.closure check`。
- 不改 `src/codist/review.py`：`check_arch_review` / `check_drawing_review` /
  `milestone_to_state` 是 service 入口，CLI 接线归后续任务；W-22…W-25 的 CLI 负例
  只证明既有拒绝路径。
- `fundamental` 的 operator 决策是声明 + 可核字段（`decided_by=operator` +
  `operator_decision`）；真正裁决通道在 REQ-139（M7）。
- 事实读取以“账本 `drawing.validated` 是图纸已注册版本的最新事实”为准：账本与注册
  投影的 revision 不一致 → `E_RUBRIC_FACTS_UNREADABLE`，恢复方式见该码 `fix`。
- 无墙钟、无网络：全部判定可用 tempfile 夹具复现；`review_rubric` 是 domain 纯判定，
  `review_checks` 只读注册事实。
