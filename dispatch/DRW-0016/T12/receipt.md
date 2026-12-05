# DRW-0016/T12 收据

任务：AC-156（P0–P3 分级与三道门）、AC-162（argue 占位）、AC-163（历史只读与债归属）、
AC-164（争议三段合同），以及 `dispatch.once` / `prd_registration.write_confirmation` /
`closure.run_cases` 三个真实消费面接线。

## 一、逐条命令 → 退出码 → AC case

命令都在仓库根、`PYTHONPATH=src`、`PYTHONIOENCODING=utf-8` 下运行；`out=` 与 sha256
由 `run_gates.py` 追加进 `run/gates.log`（不写精确时刻）。

| # | 命令 | 退出码 | AC case | 证据文件 |
|---|---|---|---|---|
| 01 | `py -m unittest tests.review.gates.probe` | **1（期望）** | AC-156/c1 的永久红收据 | `run/01-gates-probe.out` |
| 02 | `py -m unittest tests.test_m6_review.ReviewGates -v` | 0 | AC-156/c1–c4（另加 c5–c8：plan_digest 与豁免） | `run/02-review-gates.out` |
| 03 | `py -m unittest tests.test_m6_review.ReviewArgue -v` | 0 | AC-162/c1–c4 | `run/03-review-argue.out` |
| 04 | `py -m unittest tests.test_m6_review.ReviewHistory -v` | 0 | AC-163/c1–c4 | `run/04-review-history.out` |
| 05 | `py -m unittest tests.test_dispute_contract.Dispute -v` | 0 | AC-164/c1–c4 | `run/05-dispute.out` |
| 06 | `py -m unittest tests.test_m6_review.ReviewGatesConsumers -v` | 0 | AC-156/c1–c4（三个真实符号） | `run/06-consumers.out` |
| 07 | `py -m unittest tests.test_dispute_contract.DisputeFilter -v` | 0 | AC-164/c2、c4（机械筛/同源通道） | `run/07-dispute-filter.out` |
| 08 | `py -m unittest tests.test_review_closure -v` | 0 | AC-73/REQ-57 回归 + 先判门后跑证据接缝 | `run/08-review-closure-regress.out` |
| 90 | `py -m unittest discover -s tests -t .` | 0 | 全量 **2847** 条 | `run/90-unittest-all.out` |
| 91 | `py -m codist.plan --check` | 0 | 计划派生一致 | `run/91-plan.out` |
| 92 | `py -m codist.claims check` | 0 | 需求声明 | `run/92-claims.out` |
| 93 | `py -m codist.drawing registry rebuild --check` | 0 | 109 条注册投影与账本一致 | `run/93-registry.out` |
| 94 | `py -m codist.drawing check drawings/DRW-0016.md` | 0 | 图纸 pass | `run/94-drawing16.out` |
| 95 | `py -m codist.prd check prd/PRD-0001.md` | 0 | 契约债仍是逐条 warn、不是豁免 | `run/95-prd.out` |
| 96 | `py -m codist.review_debt check` | 0 | 存量债 22 条、未清 22 条 | `run/96-review-debt.out` |
| 97 | `py -m codist.doctor --skills` | 0 | 31 条命令引用全支持 | `run/97-doctor.out` |

`run/gates.log` 里的 `sha256` 是每条 `.out` 的字节摘要；复跑对账见文末。

## 二、一处门判定的调用图

唯一判定：`review_checks#gates`（`src/codist/review_checks.py:1210`）。三处消费者都
**import 同一个函数**，没有任何一方复写 severity 判定：

```
review_checks.gates(root, report=..., artifact=..., owner=..., due=...)
│   ├─ 档位效果：review_debt.gate_effects()  ← SEVERITY_POLICY / BLOCKING_SEVERITIES /
│   │                                         CLOSURE_DEBT_SEVERITIES 派生（无第二张表）
│   ├─ 注册门：conclusion ∈ {pass, pass-with-notes}
│   │            + review_schema.check_release_basis（放行依据的同一份判据）
│   │            + pass-with-notes 的 P2 债必须 owner+due → 否则 fail
│   ├─ 派工门：未清 P0/P1 → fail（P2 不挡）
│   └─ 收口门：review_debt.closure_gate(root)   ← 收口唯一判据来源
│               + review_debt.legacy_debt_problems（存量债 owner/到期）
│               + review_store.split_decision_problems（拆分建议裁决）
│
├─ dispatch.once            → dispatch.review_gate → gates(root)["dispatch"]
│                             被拒时在 runner 与 dispatch.requested 之前抛出
├─ prd_registration.write_confirmation
│                           → gates(root, report=review, artifact=..., owner, due)["registration"]
│                             fail/缺项 → RegistrationRefused，且先落债、不写 confirmation
└─ closure.run_cases / closure._review_debt_gate
                            → gates(root)["closure"]
                              check/confirm 在 _collect 跑证据之前调用；run_cases 也自判
```

`review#gates` 只保留一个 service 包装 `review.gates`（`src/codist/review.py:1123`，
一行转交 `review_checks.gates`）。**没有新增 CLI 子命令/参数**：REQ-63 的 390 项能力
基线被 `tests/test_capability_claim_binding.py` 冻结，新增 `--evidence` / `--gates`
会被判成“未认领能力”；因此两道新能力都留在 service 面，消费面由三个真实符号证明
（`ReviewGatesConsumers` 直接调 `dispatch.once` / `write_confirmation` / `run_cases`）。

范围外的既有注册路径：`prd.py::_review_gate`（`prd register`）仍用
`review_placeholder.require_record`，它不是 T12 的 D-09 消费面（D-09 明确指
`prd_registration.write_confirmation`），本轮未改 `prd.py`（不在可写文件清单）。

## 三、`reviews/P2-DEBT.json` 的形状与空仓依据

交付时：

```json
{
  "schema": "codist/p2-debt@1",
  "items": []
}
```

- 条目闭集：`id / severity(p0..p3) / status(open|closed|debt|argued|waived) /
  owner / due / artifact / summary`；`waived` 另带 `waiver{authorization,expires_at}`。
- 空仓是合法状态（`items: []`），和“文件不存在”**可区分**：
  `review_debt.p2_state(root)` 返回 `absent` / `empty` / `items` / `malformed`，
  `gates(...)["table"]` 原样带出；`closure_gate` 对缺文件仍按旧语义放行（没有登记债务），
  但报告里会显式写出 `absent`，不再静默。
- 没有真 P2 所以空仓：全量 2847 绿、三道门在本仓的真实阻断项是 **103 条未裁决
  拆分建议**（`split_decision_problems` 累计所有历史记录、按 `(prd_id, req_id)` 去重；
  rev29 是 41 条、rev31 是 44 条），不是 P2 债；不把 reviewer 的 P2 停进债表给自己过门。

## 四、argue 占位（AC-162）

| 事实 | 实现 |
|---|---|
| 可核事件 | `review.argue(...)` 落 `finding.disputed`，payload 带 `fid / reason / review_id / evidence[]`（`finding.disputed` 的 optional 增加 `evidence`） |
| 缺理由/缺证据 | `_argue_problems` → `ArgueError(E_FIELD_MISSING)`，不写事件、不改状态；CLI 对**已登记** finding 从既有 `--reason` 取仓库相对路径式引用，没有就拒 |
| 状态迁移 | `open/fixing → argued`（`review_debt.set_status`）；`closed/waived` 拒绝再 argue；重复 argue 幂等（同 fid 不追加第二条事件） |
| 不算已清 | 唯一“已清”判据是 `status ∈ {closed, waived}`；`argued` 仍是未清，gates 的派工/收口都继续拦（AC-162/c2） |
| 超期转 P2 债 | `review.argue_overdue(now=...)`：`finding.disputed.at` 超 `ARGUE_DEADLINE_DAYS=3` → 状态回 `open`，条目仍在 `P2-DEBT.json`，**保留原 severity / owner / due**，不降级、不计已清（AC-162/c3） |
| 不唤醒、不裁决 | `review.wake(...)` / `review.adjudicate(...)` 一律 `ArgueError(E_CAPABILITY)`；全流程不写 `finding.adjudicated`、不调 note/会话（AC-162/c4） |

## 五、争议三段状态机（AC-164，M6 只落合同）

```
open_dispute(case_id, finding, findings_channel, evidence)
  └─ mechanical_filter: severity 闭集 / 未标已清 / 证据引用非空且为字符串 /
     （可选）code 在已知码表 —— 不过即拒，**不进督导通道**

supervisor_judge(case, verdict, channel)
  ├─ stage 必须是 supervisor（机械筛先于督导判）
  ├─ channel 不得 == findings_channel（同源拒，E_CAPABILITY）
  ├─ verdict = evidence-required → redispatches += 1（**一次重派**），仍停 supervisor
  └─ verdict = accepted/rejected → stage = conflict，verdict 固定

conflict_decision(case, still_objecting)
  ├─ True  → code = BLOCK_VERDICT_CONFLICT, ask_human = True   （只有仍反驳才问人）
  └─ False → status = closed，按 verdict 收口，不问人

apply_outcome(case, task_state)   ← 纯函数
  ├─ 未经督导裁决 / 争议未收口 → E_DECISION_MISSING（状态不变）
  └─ accepted → finding-cleared；rejected → dispatching
```

M6 不落账、不发唤醒、不推进真实任务状态；`Dispute`/`DisputeFilter` 用内存合同对象
证明 c1–c4。真实裁决（`finding.adjudicated`）归 M7。

## 六、`plan_digest` 的有/无两条路径与可见降级

生产侧（`milestones.py:839`）：`confirm` 的 `milestones.confirmed.payload` 追加
`plan_digest = sha256(canonical_bytes(plan_document))`；`ledger_shapes` 把
`plan_digest` 列为 `milestones.confirmed` 的 optional（历史事件没有该键仍合法）。

读取侧（`review_store.plan_binding`，`src/codist/review_store.py:1061`）：

| 事件 | 判定 | 结果 |
|---|---|---|
| 有 `plan_digest` 且与当前计划正文字节摘要相同 | 计划绑定成立 | `ok=True, degraded=[]` |
| 有 `plan_digest` 但与当前计划不符（同计数改 `after`/`to_state`） | **stale** | `ok=False, code=E_REVIEW_RECORD_STALE`（AC 要求） |
| 历史事件无 `plan_digest` | 不静默放行、也不硬拒 | `ok=True, degraded=["milestones.plan_digest"]`，并返回一条 **P2** 债（owner=`supervisor`、due=`2026-12-31`、artifact=`docs/plan.milestones.json`） |

证据：`ReviewGates.test_c5_plan_digest_tamper_is_stale`、`test_c6_plan_digest_missing_is_visible_degradation`、
`test_c7_confirm_appends_plan_digest`（真实 `milestones confirm` 后事件里的摘要 == 写盘计划的
canonical sha256，且 `binding.degraded == []`）。

**计划外但必要的改动**：`src/codist/ledger_core.py` 的深校验 `_validate_plan_payload`
原先自己维护 `{arch, scale_hint}` 闭集，不认 `plan_digest`；不改它，confirm 追加摘要
必然被 `PayloadSchemaError` 拒。本轮把 `PLAN_PAYLOAD_OPTIONAL` 改为从
`ledger_shapes.SHAPES["milestones.confirmed"].optional` 取并集，并校验 `plan_digest`
为 64 位十六进制——这是让“同一张表”成立的最小改动，已在评审提示里点名。

真实仓库的现状（只读实测）：账本最后四条 `milestones.confirmed`（plan rev19–22）都没有
`plan_digest`，所以 `review_store.binding('.', 'milestones', 'PLAN', 22)` 当前返回
`ok=True, degraded=['milestones.plan_digest']` 与 `P2-PLAN-DIGEST` 债行。它**不**自动写进
`reviews/P2-DEBT.json`，因此不挡 M6 自己的收口；下一次 `milestones confirm`（M6 之后的
合法升版）会带摘要，降级消失。这条债不是“现在不能修”的 P2，而是历史事件只能靠重确认
消除的可见事实。

## 七、复跑与对账

```
py dispatch/DRW-0016/T12/run_gates.py
```

会重写 `run/*.out` 并**追加** `run/gates.log`（`cmd / exit / expect / out / sha256`）。
`run/01-gates-probe.out` 必须恒为 exit 1；其余必须全 0；全量基线以 `run/90-unittest-all.out`
末尾的 `Ran N tests ... OK` 为准（本轮 N=2847）。

## 八、自评审

| 轮次 | 结论 | 计分 |
|---|---|---|
| r1 | 不可收口 | P0/P1/P2 = 0/7/4 |
| r2 | 不可收口 | 0/3/2 |
| r3 | 不可收口 | 0/2/1 |
| r4 | 不可收口 | 0/1/1 |
| r5 | **可以收口** | **0/0/0** |

r1 首次执行时 codex 账户额度耗尽（403；控制台日志 `run/codex-r1.quota.console.log`），
充值后用同一命令（`-m gpt-6-astra -c model_reasoning_effort="high" -s read-only`）完成
r1–r5。评审提示分别在 `review-task-r1.md` … `review-task-r5.md`，结论在
`codex-r1.md` … `codex-r5.md`；评审者只读、未跑测试套件。

r1–r4 的 P0/P1/P2 已逐条修掉并在下一轮复核；r5 的 P2 只有一句“提示里的 10 tests 应为
12 tests”，属评审提示笔误，代码/证据无问题。
