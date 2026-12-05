STATUS: done

# DRW-0016/T12 报告

## 结论

T12 四条 AC 全部落地并通过：

- AC-156：P0–P3 三道门由 `review_checks#gates` **一处判定**；`dispatch.once` /
  `prd_registration.write_confirmation` / `closure.run_cases` 三个真实消费面接线；
  P1 未清拒派工、P2 只挡收口、pass-with-notes 带 owner+到期 的 P2 债可注册、
  fail/缺项只登记为债。
- AC-162：argue 落 `finding.disputed`（理由 + 证据引用）、状态 `open/fixing → argued`、
  裁决前不计已清、超期转收口债且保留原 severity/owner/due、M6 不裁决不唤醒。
- AC-163：`@1`/`prd-review@1` 只读可查但不得作注册/派工依据；存量债缺 owner/到期即拒；
  拆分建议累计未裁决挡收口；历史记录仍可读。
- AC-164：争议三段合同（机械筛 → 督导判（通道不得同源）→ 只有仍反驳才
  `BLOCK_VERDICT_CONFLICT` 问人）；发回证据自查算一次重派；裁决前不得改变任务状态；
  M6 只落合同，不实现裁决。

顺带关闭 T08/T09 的唯一 P1：`milestones.confirmed` 追加可选 `plan_digest`；
有摘要时同计数改 `after`/`to_state` 判 stale；历史事件无摘要时
`binding.degraded=["milestones.plan_digest"]` + 带 owner/到期 的 P2 债，不是静默放行。

## 证据

| # | 命令 | 退出码 | 结果 |
|---|---|---|---|
| 01 | `tests.review.gates.probe` | **1（期望）** | 永久红收据，文案逐字命中 |
| 02 | `tests.test_m6_review.ReviewGates -v` | 0 | 12 tests（c1–c4 + c5–c12） |
| 03 | `tests.test_m6_review.ReviewArgue -v` | 0 | 5 tests |
| 04 | `tests.test_m6_review.ReviewHistory -v` | 0 | 4 tests |
| 05 | `tests.test_dispute_contract.Dispute -v` | 0 | 4 tests |
| 06 | `tests.test_m6_review.ReviewGatesConsumers -v` | 0 | 5 tests |
| 07 | `tests.test_dispute_contract.DisputeFilter -v` | 0 | 4 tests |
| 08 | `tests.test_review_closure -v` | 0 | 11 tests（回归 + 先判门后跑证据接缝） |
| 90 | `py -m unittest discover -s tests -t .` | 0 | **2847 tests, OK** |
| 91–97 | plan / claims / registry / drawing / prd / review_debt / doctor | 全 0 | 见 `run/*.out` |

每条 `.out` 的 sha256 在 `run/gates.log`（本轮 16 行）；旧四轮日志保留在
`run/gates-r1-r4.log`。`run/01-gates-probe.out` 恒为 exit 1，其余恒 0。

## 一处门判定

`review_checks.gates`（`src/codist/review_checks.py:1221`）是唯一判定：
档位效果从 `review_debt.gate_effects`（由 `SEVERITY_POLICY` 派生）取；收口面直接委托
`review_debt.closure_gate`，另加存量债归属与拆分裁决；注册面复用
`review_schema.check_release_basis` 与既有输入复核器（材料/pin/coverage）。

三个消费者：

- `dispatch.once` → `dispatch.review_gate` → `gates(root, now=requested.at)["dispatch"]`
- `prd_registration.write_confirmation` → `gates(..., report, artifact, now=at)["registration"]`
- `closure.run_cases` / `closure._review_debt_gate` → `gates(root, now=...)["closure"]`

`review.gates` 只有一行 service 包装。**没有新增 CLI 子命令/参数**：REQ-63 的 390 项
能力基线被 `test_capability_claim_binding` 冻结，新增旗标会被判未认领能力；因此门与
证据引用都留在 service/既有 `--reason` 面（已登记 finding 必须在理由里带仓库相对路径
式证据引用）。

## 评审计数

| 轮次 | P0/P1/P2 | 处置 |
|---|---|---|
| r1 | 0 / 7 / 4 | 全部修：缺报告绕过、`__main__` 顺序、实际绑定、裁决前核销、重复登记降级、无摘要 pin/计数、旧拆分建议遗忘；P2 四条同轮修 |
| r2 | 0 / 3 / 2 | 修：artifact 必需、未裁决争议的核销、ARCH pin 缺失；豁免到期/派工时钟 |
| r3 | 0 / 2 / 1 | 修：独立 artifact 七字段 + 无路径回退；`add_rows` 未裁决保护；证据重跑 |
| r4 | 0 / 1 / 1 | 修：scope 坏项不再静默过滤（`_scope_view`）；正式证据/收据更新 |
| r5 | **0 / 0 / 0** | **可以收口（本轮评审范围）** |

评审者只读、未跑测试套件。中途 codex 账户额度耗尽（403，日志
`run/codex-r1.quota.console.log`），充值后按同一命令完成 r1–r5；最终结论来自 r5。

## 已知边界（事实，不粉饰）

1. **`src/codist/ledger_core.py` 是计划外但必要的改动**：`_validate_plan_payload`
   原先自己维护 `{arch, scale_hint}` 可选键闭集，不认 `plan_digest`；不改它则
   `milestones confirm` 追加摘要必被 `PayloadSchemaError` 拒。本轮把可选键集合改为
   与 `ledger_shapes.SHAPES["milestones.confirmed"].optional` 取并集，并校验 64 位十六进制。
   r2/r5 评审认可这是兼容修改。
2. **`prd.py::_review_gate`（`prd register`）仍是范围外既有路径**：它用
   `review_placeholder.require_record`，不是 T12 的 D-09 消费面。因此不能宣称
   “全仓注册只剩一处判定”；T12 统一的是 `write_confirmation` 这一注册消费者，
   以及 dispatch/closure 两个执行消费者。
3. **没有 `review#gates` CLI 子命令**：390 项能力基线冻结，新增子命令/旗标会让既有
   能力测试报未认领。CLI 侧只留 `review.gates` service 包装；判定的真实接线由
   `ReviewGatesConsumers` 直接调三个真实符号证明。
4. **无摘要计划绑定的债不自动落表**：`binding` 返回 `P2-PLAN-DIGEST` 债行，但
   `gates` 只把它放进注册回执，不写 `reviews/P2-DEBT.json`——否则 M6 自己的 plan rev22
   会把自己的收口挡住。真实仓库 `review_store.binding('.', 'milestones', 'PLAN', 22)`
   当前返回 `degraded=['milestones.plan_digest']` + 这条 P2 债（只读实测）。
5. **拆分建议按“累计、去重”口径**：真实仓库返回 **103 条**未裁决（rev29=41、
   rev31=44；历史版本的未决建议不被新版本抹掉）。这是 r2 要求的保守口径。
6. **真实 `codist.closure check` 未运行**（任务书禁止：会 append 事件）。T12 证明的是
   门判定与消费者接线，不是 M6 已收口。

## M6 还差什么才能收口（实际看到的事实）

1. **103 条拆分建议未裁决**：补 `reviews/PRD-0001.split-decisions.json`
   （`codist/split-decisions@1`，`items[].{req_id,decision∈accept|reject|defer}`）。
   在此之前 `gates('.')["closure"]` 返回 103 条 `E_DECISION_MISSING`。
2. **`reviews/P2-DEBT.json` 为空**：没有真 P2，收口债为 0；`REVIEW-DEBT.json` 的
   22 条存量债仍有 owner/due（不挡收口，但仍是未评审债务）。
3. **plan rev22 缺 `plan_digest`**：当前 M6 计划确认事件是历史事件，绑定可见降级；
   合法升版重确认会带摘要（本轮禁止对真实仓库跑 `milestones confirm`，所以没有做）。
4. **PRD-0001 rev31 的评审记录是 `prd-review@1`**：只能读、不能作注册/派工依据；
   若 M6 需要新注册，必须先有一份 `codist/review@2` 的可放行报告。
5. **M6 自己的 `closure check/confirm`** 未跑；任务状态、`milestone.closed` 事件与
   证据摘要属于后续收口动作，不在 T12 的只读证据范围。
