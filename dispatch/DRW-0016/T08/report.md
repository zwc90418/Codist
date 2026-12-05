STATUS: done

# DRW-0016 / T08 报告：报告三轴由机器算 + `codist/review@2` 契约

## 1. 结论

- `src/codist/review_model.py`（新）：`axes(root, type, artifact)` 从**注册事实与账本**
  算三轴；`check_axes(root, type, artifact, declared)` 只核报告声明，不采纳声明。
  AC-153 的 c1…c4 全部有真断言（无上一版 delta 被拒、stage 与账本不符被拒、三轴一致
  放行、缺 mode/stage 被拒）。
- `src/codist/review_schema.py`：升 `codist/review@2`（字段闭集、64 KB / 40 条 / 600 字
  上限只在这一处、稳定排序、逐字节可复现、`@1` 只读且不可放行）。AC-155 的 c1…c4 全绿。
- `src/codist/review.py`：写报告路径改为构造 `@2` 文档 → `review_schema.validate_report`
  → 渲染，不复制上限常量；T02 的通道 JSON 围栏保持在第一段，`test_review_channel`
  28 条全绿。
- `tests/review_model/axes/probe.py`：永久红收据，按图纸 `expect_exit=1` 退 1，文案逐字
  `test_c1 期待无上一版时拒绝 delta，review_model#axes 尚未实现，AC-153/c1`。
- 全量测试 **2789 tests / OK**（`run/90k-unittest-all.out`）；`docs/DRW-0016.md` 的
  `drawing check`、`prd check`、`registry rebuild --check`、`plan --check`、
  `claims check`、`review_debt check`、`doctor --skills` 全部 exit 0。

## 2. 证据（最终代码，k 系列）

| # | 命令 | 退出 | 证据 | 对应 AC |
|---|---|---|---|---|
| 01k | `py -m unittest tests.review_model.axes.probe` | **1（期望）** | `run/01k-axes-probe.out` | AC-153/c1 红收据 |
| 02k | `py -m unittest tests.test_m6_review.ReviewAxes -v` | 0 | `run/02k-review-axes.out` | AC-153/c1–c4 |
| 03k | `py -m unittest tests.test_m6_review.ReviewReport -v` | 0 | `run/03k-review-report.out` | AC-155/c1–c4 |
| 04k | `py -m unittest tests.test_m6_review.ReviewEntry -v` | 0 | `run/04k-review-entry.out` | T07 回归 |
| 05k | `py dispatch/DRW-0016/T08/run/_repro.py` | 0 | `run/05k-report-repro.out` | AC-155/c3：`bytes=944 sha256=afdceacd… identical=True` |
| 90k | `py -m unittest discover -s tests -t .` | 0 | `T08-T09/run/90k-unittest-all.out` | `Ran 2789 tests` / `OK` |
| 98k | `py -m unittest tests.test_review_channel` | 0 | `T08-T09/run/98k-review-channel.out` | T02 兼容（28 条） |
| 91k–97k | `plan --check` / `claims check` / `drawing registry rebuild --check` / `drawing check DRW-0016` / `prd check` / `review_debt check` / `doctor --skills` | 0 | `T08-T09/run/91k…97k-*.out` | 合批门 |

`gates.log` 的每一行都带 `out=` 与按落盘字节重算的 64 位 sha256；旧轮次（01…98、
f/g/h/i/j 系列）原样保留，各有 `ANNOTATION` 说明与最终 k 系列的关系。

## 3. 三轴推导依据（读的是哪几个注册表/事件）

| 轴 | 判据 | 读取面 |
|---|---|---|
| `type` | `review_schema.TYPES` 闭集 | `review_schema.check_type` |
| `mode` | 有已注册上一版 → `delta`，否则 `baseline` | 账本注册事实（`prd.registered` / `arch.registered` / `drawing.validated`）∪ 注册投影（`prd/REGISTRY.json`、`arch/REGISTRY.json`、`drawings/REGISTRY.json`）；`milestones.confirmed.object.rev` |
| `stage` | 六档：`arch.registered` → `milestones.confirmed` → `drawing.validated` → `task.*` / 归属得上的 `milestone.closed` / `drawing.closed`（`drawing.reopened` 撤销完工、不抹掉开工） | `ledger_store.Ledger.verified_events`；计划顺序只作证据 |

不新增事件类型；注册表/账本读不了、坏条目、非法 revision、目录路径一律 fail-closed；
投影落后账本时以账本注册事实为准（真实 `arch/REGISTRY.json` 只到 rev4、账本到 rev17）。

## 4. 评审计数

| 轮次 | P0 | P1 | P2 | 结果 |
|---|---|---|---|---|
| r1 | 0 | 6 | 3 | 修完 |
| r2 | 0 | 4 | 2 | 修完 |
| r3 | 0 | 3 | 1 | 修完 |
| r4 | 0 | 3 | 1 | 修完 |
| r5 | 0 | 3 | 1 | 修完 |
| r6 | 0 | 1 | 1 | 修完 |
| r7 | 0 | **1** | 0 | 见 §5 |

r7 的唯一 P1 是“里程碑计划正文的不可变摘要”：`milestones.confirmed` 的 payload 没有
plan hash，本轮可写面不含 `ledger_shapes.py` / `ledger_core.py` / `milestones.py`，无法
在不改合同的前提下闭合。按 worker“只申请、不自裁”的规矩，已写
`dispatch/DRW-0016/T08-T09/propose.md`（schema 变更提案）并在此如实登记，**没有**
把它伪装成已关闭，也没有越权改账本形状。

## 5. 已知边界

- `run` 产生的是 `@2` 运行记录，不是放行依据：`coverage` 为空、`independence_declared`
  为 false、未注入时钟时 `at=unspecified`；`check_release_basis` 会拒绝它。
- 真实账本没有 `task.*` / `dispatch.*` 事件，所以当前 M6 图纸判 `已出图未开工`；已有
  对应 `milestone.closed` 的图（DRW-0017/DRW-0018）判 `已完工`。这是数据缺口，不是
  判定放宽。
- 里程碑计划的正文摘要：见 §4 与 `propose.md`；PRD / ARCH / 图纸的输入绑定已闭合。
- 历史评审记录 `@1` 只能读、不能放行；`reviews/DRW-0017.rev1.review.r1.json` 在
  `ReviewReport.test_c4` 里被真实读入验证。
