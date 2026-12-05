# DRW-0016 / T12：P0–P3 三道门与收口债、argue 占位、争议三段、历史只读 + 三个消费者接线

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

T12 是 M6 的最后一张任务，也是**唯一会改到既有关闭路径**的一轮：`dispatch`、`prd_registration`、
`closure` 三个真实消费面都要改成消费同一处门判定。宁可慢，不许把门写成两套。

| 任务 | 认领 |
|---|---|
| T12 | AC-156（REQ-131，P0–P3 分级与三道门）、AC-162（REQ-137，argue 占位）、AC-163（REQ-138，历史只读与债归属）、AC-164（REQ-139，争议三段合同）+ 三个消费者接线 |

## 一、现状（我实测，2026-11-14 19:50）

| 证据 | 命令 | 现状 |
|---|---|---|
| C-01 | `py -m unittest tests.review.gates.probe` | **红（期望）**：`tests/review/gates/` 不存在 |
| C-02 | `py -m unittest tests.test_m6_review.ReviewGates` | **红**：类不存在 |
| C-03 | `py -m unittest tests.test_m6_review.ReviewArgue` | **红**：类不存在 |
| C-04 | `py -m unittest tests.test_m6_review.ReviewHistory` | **红**：类不存在 |
| C-05 | `py -m unittest tests.test_dispute_contract.Dispute` | **红**：`tests/test_dispute_contract.py` 不存在 |
| C-06 | `py -m unittest tests.test_m6_review.ReviewGatesConsumers` | **红**：类不存在 |
| C-07 | `py -m unittest tests.test_dispute_contract.DisputeFilter` | **红**：同上 |

已有可复用件（**必须先读真实签名**，不要平行造）：
- `src/codist/review_debt.py`：`SEVERITY_POLICY` / `ESCALATION_RULES` / `ESCALATION_PRINCIPLE`、
  `p2_path` / `validate_p2` / `open_p2` / `close_p2` / `closure_gate` / `escalate` / `open_severity`；
- `src/codist/review_checks.py`（T08/T09）：`bind_inputs`；`review_schema.py`：`@2`、`finding()`；
- `src/codist/dispatch.py::once`（第 436 行）、`src/codist/prd_registration.py::write_confirmation`（第 202 行）；
- `src/codist/closure.py`：私有 `_run_cases`（第 493 行）+ `_review_debt_gate`（第 682 行，已消费
  `review_debt.closure_gate`，但 `reviews/P2-DEBT.json` 目前**不存在**）。
- `tests/review/main/probe.py`（T07 的永久红收据样板）。

## 二、要做的事

### 1. 一处门判定（AC-156）

在 `review_checks`（或与 `review_debt` 同源的一处）提供 `gates(...)`：读**同一张表**产出三处结论
`registration` / `dispatch` / `closure`：
- 注册门：`pass` **或** `pass-with-notes`（带 P2 债，债必须带 owner+due）可注册；`fail` 或"缺项"
  **只能登记为债**，不得注册；
- 派工门：只认 P0/P1 已清（有未清 P1 → 拒派工）；
- 收口门：只认 P2 债已清（或被 operator 显式豁免入账）；P2 **不阻塞派工**。
- P0–P3 分级按 `review_debt.SEVERITY_POLICY`；判不准时按**跨门槛取高**（`escalate`）。
- 新增 `reviews/P2-DEBT.json`（`codist/p2-debt@1`，`items: []` 起）；**空仓不算缺文件**，
  但缺文件与空仓要能区分（`closure_gate` 现有行为：文件不存在返回空 → 你负责让它显式化）。

### 2. 三个消费者接线（同一轮必须真跑）

- `src/codist/dispatch.py::once`：派工前过 gate（P0/P1 未清 → 拒），拒时不写 `dispatch.requested`；
- `src/codist/prd_registration.py::write_confirmation`：注册前过 gate，`pass-with-notes` 允许注册并落债；
- `src/codist/closure.py`：把 `_run_cases` 暴露成公开 `run_cases(...)`（薄包装，签名写清），
  收口前过 gate（P2 未清 → 拒，且**先判门、后跑证据**，保持现有 `_review_debt_gate` 的语义）。
  `ReviewGatesConsumers` 直接调这三个真实符号（不伪造 CLI）。

### 3. argue 占位（AC-162）

`codist.review argue`（T07 已有子命令）要落**可核事件**：finding 从 `open/fixing` → `argued`，
附反驳理由 + 证据引用；缺理由或缺证据引用即拒；**被 argue 的 finding 在裁决前不得被当成已清**；
超期未裁决**自动转 P2 债**（带 owner/due）；M6 **不许**唤醒会话、**不许**裁决（越权即拒）。

### 4. 历史只读 + 债归属（AC-163）

- `@1` / `prd-review@1` 记录**只读可查**，但**不得**作为注册或派工依据；
- 存量债（`reviews/REVIEW-DEBT.json` 现有 22 条，owner=supervisor、due=2026-12-31）缺 owner 或到期即拒；
- PRD 评审里的 41 条拆分建议必须先裁决（accept / reject / defer）才进 M6 收口，未裁决挡收口；
- 记录仍可读且不冒充许可。

### 5. 争议三段合同（AC-164，M6 只落合同）

`tests/test_dispute_contract.py` 新建：`Dispute`（c1…c4）+ `DisputeFilter`。
- 机械筛先于督导判；督导通道**不得与 findings 来源同源**（同源被拒）；
- **只有争议方仍反驳**才 `BLOCK_VERDICT_CONFLICT` 问人；督导可发回证据要求自查（算**一次重派**）；
- 裁决前任务状态**不得改变**，裁决后按结论推进；
- M6 **不实现裁决**（裁决归 M7），只落合同与 cases。

### 6. 顺带关掉 T08/T09 的唯一 P1（我已知情，本轮必须修）

`milestones.confirmed` 的 payload 缺计划正文摘要，导致计划绑定只能核 pin + 两个计数。做法（**加性、向后兼容**）：
- `milestones.py` 的 confirm 路径在 payload 里**追加可选** `plan_digest = sha256(canonical_bytes(plan_document))`；
- `ledger_shapes.py` 的 `milestones.confirmed` 把 `plan_digest` 列为 optional；
- `review_store` / `review_checks` 在**有** `plan_digest` 时按它判计划绑定；**没有**时（历史事件）
  不静默放行：报告里写 `binding.degraded=["milestones.plan_digest"]` 并给一条带 owner/due 的
  **P2 债**（不是 P3、不是 warning），且不得因此挡 M6 自己的收口（M6 的 confirm 事件会带摘要）。
- 补测试证明：同计数但改 `after`/`to_state` 的篡改在**有摘要**时被判 stale。

## 三、硬规矩

1. 只写：`src/codist/review_checks.py`、`review_debt.py`、`review.py`、`dispatch.py`、
   `prd_registration.py`、`closure.py`、`milestones.py`、`ledger_shapes.py`、`review_store.py`、
   `tests/test_m6_review.py`、`tests/test_dispute_contract.py`、`tests/review/gates/`、
   `tests/fixtures/`、`reviews/P2-DEBT.json`、`dispatch/DRW-0016/T12/`。
2. **不碰** `prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、`skills/`；**不许**对真实仓库根跑
   `codist.closure check`（会 append 事件）、`prd confirm`、`arch register`、`milestones confirm`。
3. 不 Git（不 add/commit/reset/checkout/clean）。
4. 不伪造证据；`gates.log` 只许命令/工具追加（`out=` + sha256、`ANNOTATION` 不写精确时刻）。
5. **不许 skipTest、空断言、`assertTrue(True)`；不许改既有测试**（`ReviewEntry`/`ReviewAxes`/
   `ReviewReport`/`ReviewInput` 与 `tests/review/main/probe.py` 的文案必须继续绿/继续红）。
6. `tests/review/gates/probe.py` 是**永久红收据**（`expect_exit=1`）：先真实调用，再**无条件**
   `self.fail(...)`，文案逐字 `test_c1 期待 P1 未清时派工被拒，review#gates 尚未实现，AC-156/c1`。
7. **收口前先判门、后跑证据**这条语义不许回退；`review_debt.closure_gate` 仍是唯一判据来源。
8. 本轮自评审必须收到 **0/0/0**：任何 P2 都要当场修掉，**不许**把 P2 停进 `P2-DEBT.json` 给自己过门
   （那会让 M6 收口被自己挡）。若真出现"现在不能修"的 P2，写 `propose.md` 并停，不要自行降级成 P3。

## 四、要读的文件

- `drawings/DRW-0016.md`（rev4）T12：`deliverables`、7 条 `steps`、`done_when.fail`、`must_not`。
- `reqdiscuss/codist/2026-11-11-m6-review.md` §「findings 分级 P0–P3 与三道门」§「argue 占位」
  §「历史评审记录与债务归属」§「争议裁决合同（M6 只落合同，M7 实现）」。
- `prd/PRD-0001.md` 的 AC-156 / AC-162 / AC-163 / AC-164 原文（cases 命令逐字）。
- `src/codist/review_debt.py` 全文（含 `validate_p2` 的形状要求）；
  `tests/test_review_closure.py`（既有接缝用例：假执行器证明"先判门后跑证据"）。

## 五、证据

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8

:: dispatch/DRW-0016/T12/run/
py -m unittest tests.review.gates.probe                      > run/01-gates-probe.out 2>&1      :: 期望 exit 1
py -m unittest tests.test_m6_review.ReviewGates -v           > run/02-review-gates.out 2>&1
py -m unittest tests.test_m6_review.ReviewArgue -v           > run/03-review-argue.out 2>&1
py -m unittest tests.test_m6_review.ReviewHistory -v         > run/04-review-history.out 2>&1
py -m unittest tests.test_dispute_contract.Dispute -v        > run/05-dispute.out 2>&1
py -m unittest tests.test_m6_review.ReviewGatesConsumers -v  > run/06-consumers.out 2>&1
py -m unittest tests.test_dispute_contract.DisputeFilter -v  > run/07-dispute-filter.out 2>&1
py -m unittest tests.test_review_closure -v                  > run/08-review-closure-regress.out 2>&1

:: 门 + 全量（dispatch/DRW-0016/T12/run/）
py -m unittest discover -s tests -t .                > run/90-unittest-all.out 2>&1
py -m codist.plan --check                            > run/91-plan.out 2>&1
py -m codist.claims check                            > run/92-claims.out 2>&1
py -m codist.drawing registry rebuild --check        > run/93-registry.out 2>&1
py -m codist.drawing check drawings/DRW-0016.md      > run/94-drawing16.out 2>&1
py -m codist.prd check prd/PRD-0001.md               > run/95-prd.out 2>&1
py -m codist.review_debt check                       > run/96-review-debt.out 2>&1
py -m codist.doctor --skills                         > run/97-doctor.out 2>&1
```

口径：01 **期望 exit 1**；其余全 exit 0。全量基线 **2789**，写实际数字。
`reviews/P2-DEBT.json` 交付时 `items` 为空（没有真 P2 就别造）。

## 六、自评审（必须）

`review-task-r1.md`：让评审者只读审查——①三处门是否**同一处判定**（有没有 second opinion 平行实现）；
②"先判门后跑证据"是否仍成立（有没有先跑命令再拒）；③argue 是否真的不改结论、不裁决、不唤醒；
④争议三段是否做到"只有争议方仍反驳才问人"；⑤`@1` 与 41 条拆分建议是否真被挡；
⑥`plan_digest` 缺失时是否**可见降级**而不是静默放行；⑦有没有改既有测试或把 P2 停进债表给自己过门。
**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/DRW-0016/T12/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/T12/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0。

## 七、回执

- `dispatch/DRW-0016/T12/receipt.md`：逐条命令 → 退出码 → AC-156/162/163/164 的哪条 case；
  **一处门判定的调用图**（哪三处 import 它）；`P2-DEBT.json` 的形状与空仓依据；
  争议三段的状态机（谁判、什么时候问人）；`plan_digest` 的有/无两条路径与可见降级证据。
- `dispatch/DRW-0016/T12/report.md`（首行 `STATUS: done`）：结论、证据表、评审计数、已知边界、
  **M6 还差什么才能收口**（你实际看到的事实，不要粉饰）。
- 写完发一条：
  `py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0016/T12 done: dispatch/DRW-0016/T12/report.md"`
