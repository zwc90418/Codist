STATUS: done

# DRW-0016 / T10 报告：PRD baseline 六问 + delta 档位与出口

任务：T10（AC-157 / REQ-132、AC-158 / REQ-133）。依赖 T08/T09。
交付物：`src/codist/review_rubric.py`（新）、`src/codist/review_checks.py`（增量）、
`src/codist/review_schema.py`（可选 `rubric` 段 / `coverage.lines` 容器级形状）、
`tests/review_rubric/prd_baseline/probe.py`、`tests/test_m6_review.py` 的
`PrdBaseline`（c1…c4）与 `PrdDelta`（c1…c5）、`dispatch/DRW-0016/T10/receipt.md`。

## 1. 结论

- **六问有固定题面与固定码**：`PRD_BASELINE_QUESTIONS` 六条（id / 固定码 / 证据要求
  各一），码表只有 `review_rubric.RULES` 一处（40 个 `E_RUBRIC_*` 码，每个带可执行
  `fix`）；缺一问 → `E_RUBRIC_QUESTION_MISSING`，finding 无锚点/REQ 证据 →
  `E_RUBRIC_EVIDENCE_MISSING`，伪遗漏 → P2 降级（候选集是机器下限）。
- **五档与出口从账本/注册事实算**：`review_checks.prd_delta_level` 折
  `review_model.stage`；影响面读已注册图纸最新快照（以账本 `drawing.validated` 的
  revision 为准）、计划的 `requirement_milestone`、已注册 ARCH 的 `components`。
  报告只作被核对的声明；出口 = 影响面 ∪ 档位 floor，`conflict_first` 在已完工时排第一。
- **删除 REQ 的三处处置**（drawing / code / arch）缺一即拒；图纸处置必须点名真实下游。
- **读事实失败一律 fail-closed**：`E_RUBRIC_FACTS_UNREADABLE`（账本/注册投影/快照/
  计划/ARCH 任一读不到或投影落后），并保留题面结论的 payload。

## 2. 证据表（最终证据 = `*r4`）

| 命令 | 退出 | 证据 | 对应 |
|---|---|---|---|
| `py -m unittest tests.review_rubric.prd_baseline.probe` | **1（期望）** | `T10/run/01r4-prd-baseline-probe.out` | AC-157/c1 红色收据（失败在 `self.fail(RECEIPT)`，文案逐字一致） |
| `py -m unittest tests.test_m6_review.PrdBaseline -v` | 0 | `T10/run/02r4-prd-baseline.out` | AC-157/c1…c4 |
| `py -m unittest tests.test_m6_review.PrdDelta -v` | 0 | `T10/run/03r4-prd-delta.out` | AC-158/c1…c5 |
| `py -m unittest discover -s tests -t .` | 0 | `T10-T11/run/90r4-unittest-all.out` | 全量 **Ran 2813 / OK** |
| `py -m codist.plan --check` | 0 | `T10-T11/run/91r4-plan.out` | 计划门 |
| `py -m codist.claims check` | 0 | `T10-T11/run/92r4-claims.out` | 认领门 |
| `py -m codist.drawing registry rebuild --check` | 0 | `T10-T11/run/93r4-registry.out` | 注册投影门 |
| `py -m codist.drawing check drawings/DRW-0016.md` | 0 | `T10-T11/run/94r4-drawing16.out` | 图纸静态门 |
| `py -m codist.prd check prd/PRD-0001.md` | 0 | `T10-T11/run/95r4-prd.out` | PRD 门 |
| `py -m codist.review_debt check` | 0 | `T10-T11/run/96r4-review-debt.out` | 评审债门 |
| `py -m codist.doctor --skills` | 0 | `T10-T11/run/97r4-doctor.out` | skill/命令门 |

`gates.log` 的每行带 `out=` 与按落盘字节重算的 sha256；`ANNOTATION` 说明
`01…03`、`*r2`、`*r3` 是中间轮，`*r4` 是最终证据（不写精确时刻）。

## 3. 评审计数（只读 reviewer，4 轮）

| 轮 | 文件 | P0 | P1 | P2 | 结论 |
|---|---|---|---|---|---|
| r1 | `T10-T11/codex-r1.md` | 0 | 6 | 3 | fail |
| r2 | `T10-T11/codex-r2.md` | 0 | 2 | 2 | fail |
| r3 | `T10-T11/codex-r3.md` | 0 | 1 | 0 | fail |
| r4 | `T10-T11/codex-r4.md` | 0 | 0 | 0 | **pass-with-notes** |

r4 的 notes 只有一条：评审者没有 Git/修改前副本，无法**证明**既有四个测试类“原样未
改”；本 worker 的做法是只追加（新增 import 一行、模块级 helper、五个新类），四个既有
类的断言与方法体未编辑；`ReviewEntry`/`ReviewAxes`/`ReviewReport`/`ReviewInput` 在
全量 2813 测试里继续绿。

## 4. 已知边界

- 不改 `src/codist/review.py`（不在可写清单）：题面经 `review_checks` 的 service
  入口暴露，CLI 接线归后续任务；W-20/W-21 的 CLI 负例只证明既有 `E_FIELD_MISSING`
  路径，六问/delta 的真证据是 `02r4`/`03r4`。
- delta 的 `diff` 内容由评审声明；机器严格核形状（未知段/键、非 REQ id、显式 null
  都拒）与影响面，字节等价性归 T09 `bind_inputs`。
- 候选集是下限：集外遗漏只记 P2 债，owner/到期由 `review_debt`（T12）消费。
- `rubric` 是 `@2` 可选段，只做容器级形状；序列化只排集合语义列表，出口优先级等
  有序声明原样保留（有写盘-读回断言）。
- 无墙钟：判定路径不读 `datetime.now()` / `time.time()`；档位/证据/伪遗漏判定全部
  可用夹具复现（测试里全部是 tempfile 夹具）。
