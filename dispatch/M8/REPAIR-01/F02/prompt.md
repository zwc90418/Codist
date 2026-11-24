# F02：`drawing amend` 的时钟、list 分支与受理丢失（升版死锁的另一半）

<!-- preflight: task=REPAIR-01/F02 order=dispatch/M8/REPAIR-01/F02/order.json stage=build write=src/codist/drawing.py,src/codist/drawing_codes.py,tests/test_drawing_amend.py,tests/test_audit_impact_grant_gate.py,tests/gate_remedies.py,docs/DRAWING-CODES.md,tests/test_gate_liveness.py -->
你是施工 worker。按 `dispatch/M8/REPAIR-01/SPEC.md` 的 **F02** 施工。**先读 SPEC。**

## 三处缺陷（已由督导复现）

1. **amend 漏传时钟**：`check` 分支在 `drawing.py:1450` 传了 `now=now_iso(...)`，
   `amend` 分支（`drawing.py:1420–1443`）**没有**；`amend_file` → `amend_findings` → `_full_findings`
   （`drawing.py:668–708`）只在 `validate_machine(...)` 里传了 `today=`，`now=None`。
   后果：`arch_impact` 的独立授权通道恒报 `E_IMPACT_GRANT_SHAPE: 存在独立任务授权但没有注入时钟`
   ——**grant 通道 100% 瘫痪**，而 grant 正是"operator 授权改已冻结内容"的唯一合法通道。
2. **`--stage list` 漏包上下文**：`drawing.py:324–348` 直接调 `validate_machine(stage="list", ...)`，
   没有像 full 分支（L364）那样包 `run_with_reason(None, block, ...)`。`run_with_reason` 只是把
   `(reason, block)` 放进 ContextVar 供影响面判定读（`arch_impact.py:37`），不包就等于告诉判定
   "本次没有候选块" → 预检**恒假红**（`E_IMPACT_HOLD` / `E_ALIGNMENT_REQUIRED`）。
3. **受理事实被静默丢弃**：升版后 `ledger_view` 按 `object.rev == drawing.rev` 严判，旧 revision 的
   `task.accepted` 全部从视图消失，`current_task` 归零。M8a rev9→rev10 因此手写了 13 条重复账本事件。

## 本单裁定

**R1 时钟透传**：`amend` 与 `check` 走**同一个时钟来源**。`amend_file(...)` 增加 `now: str`，
透传到 `amend_findings(...)` → `_full_findings(...)` → `validate_machine(now=now)`。
`today` 仍按 `verdict_day(now, today)` 派生，测试可继续单独注入 `today`。**不许**在两处各算一次时钟。

**R2 list 分支包装**：`--stage list` 分支的 `validate_machine` 调用包进 `run_with_reason(None, block, ...)`，
与 full 分支同形。**不许**改 `validate_machine` 内部或影响面判定本身（那是 F03 的活）。

**R3 受理丢失必须显式**（本单**不**做自动重放，见 SPEC"明确不采纳"）：
`amend_findings` 在差集门之后、提交之前，算出「本次升版会让哪些**已受理**任务变回待受理」：

- 取本图在旧 revision 上已 `task.accepted` 的任务 id 集合（用既有的 `_frozen_tasks`）；
- 对其中**在候选块里任务块字节变了**（用 `alignment._subst` 同口径：去掉 cosmetic 键后比 canonical bytes）
  或**候选块里被删掉**的，算作会丢受理的任务；
- 非空且未给 `--ack-drop-accepted` → 追加阻塞 finding `E_AMEND_DROPS_ACCEPTED`（新码，登记进
  `drawing_codes.py` 的码表与闭集，message 必须列出任务 id 与"块变了/被删"的区分）；
- 给了 `--ack-drop-accepted` → 不阻塞，但回执/CLI 输出仍要把清单打出来（`--as-json` 时进 `findings`？不：
  非阻塞信息用 exit 0 + stdout 一行 `dropped=<ids>`，不要伪造 finding）。

**不许**在 amend 里写任何 `task.*` 事件。受理事实仍只由督导写。

## 授权写集（越界先 propose）

- `src/codist/drawing.py`（**额度 1473 → 上限 1533**，即 +60 行；`arch/ratchet.json` 的 approval 已由
  ARCH rev30 签好，**不许改 `arch/ratchet.json`**——改它而不同时升 ARCH 会直接判 `E_ARCH_RATCHET /ratchet/baseline`）
- `src/codist/drawing_codes.py`（741/808，只许加 `E_AMEND_DROPS_ACCEPTED` 一条码）
- `tests/test_drawing_amend.py`
- `tests/test_audit_impact_grant_gate.py`（只许加 amend 走 grant 的用例）
- `tests/gate_remedies.py`（仅当新码要求 remedy 条目时）

**不许**碰 `src/codist/ledger_view.py`、`ledger/**`、`drawings/**`、`dispatch/**`、`arch/**`（除已经就位的 approval）。

## 必须的用例

1. `test_amend_passes_clock_to_impact_gate`
   —— 夹具带一个已生效的独立 grant（`arch/grants/*.json`），amend 一个被 hold 的候选块；
   改之前断言拿到 `E_IMPACT_GRANT_SHAPE`（把这条红留在回执里），改之后断言该码消失。
2. `test_list_stage_wraps_impact_context`
   —— 同一个候选块：`check_file(stage="list")` 的结果里**不再**出现 `E_IMPACT_HOLD` / `E_ALIGNMENT_REQUIRED`
   （允许多其它真问题，但这两个码必须消失）；改之前的红贴进回执。
3. `test_amend_reports_dropped_acceptances`
   —— 已受理 T01，候选块改了 T01 的 deliverables；不带旗标 → 阻塞 `E_AMEND_DROPS_ACCEPTED` 且 message 含 `T01`。
4. `test_amend_ack_lets_dropped_acceptances_through`
   —— 同夹具带 `--ack-drop-accepted`（函数级参数）→ 不阻塞，`dropped` 清单在返回值/stdout 可见。
5. `test_amend_does_not_write_task_events`
   —— amend 成功后账本里**没有**任何 `task.*` 事件（证明没偷偷重放）。

## 红→绿证据

```
py -X utf8 -m unittest tests.test_drawing_amend
py -X utf8 -m unittest tests.test_audit_impact_grant_gate tests.test_drawing_arch_pin
py -X utf8 -m codist.arch check arch/ARCH-0001.md
$env:PYTHONPATH="F:\codist\src"; py -X utf8 -m codist.drawing check drawings/DRW-0024.md --stage list
$env:PYTHONPATH="F:\codist\src"; py -X utf8 -m codist.drawing check drawings/DRW-0024.md --stage full
```

最后两条在**改之前**都要留下输出原文：`--stage list` 应含 `E_IMPACT_HOLD`/`E_ALIGNMENT_REQUIRED`；
`--stage full` 应 0 blocking。改之后 `--stage list` 里这两个码消失（若出现别的码，例如干跑记录不合规，
**照实记录**，不要去改 `dispatch/` 下的干跑记录——那是我要补的文件）。

## 自评审与回执

自评审同上（`--out dispatch/M8/REPAIR-01/F02/review-rN.json`），P0/P1/P2 清零再写回执。

回执 `dispatch/M8/REPAIR-01/F02/report.md`：结论 → 三处红证据原文 → 改动文件与行数（`drawing.py` 改前后行数）→
5 条用例逐条 → 真仓两条 check 的码名对照（改前/改后）→ 新码的注册位置（码表+闭集+remedy）→
自评审轮次与结论 → 未做/不确定项。末行 `STATUS: done` 或 `STATUS: propose`。

## 督导裁定一（授权两处场外文件，其余不变）

你停得对：新增 `E_AMEND_DROPS_ACCEPTED` 之后，码表契约与门禁存活用例都必须跟着动，而这两处不在原写集里。
**授权补进写集**（只这两个，别顺手改别的）：

1. `docs/DRAWING-CODES.md` —— 给 `E_AMEND_DROPS_ACCEPTED` 补一行契约（码名、触发条件、remedy、闭集归属），
   格式与相邻行一致，不重排既有行。
2. `tests/test_gate_liveness.py` —— 该码若属 `human_decision_only`，把 `test_human_decision_remedies_are_executable_not_readonly_diagnostics`
   的期望条数从 8 改成 **9**，并给它补一段**真实可执行**的 remedy 实跑（退 0），风格照抄既有 8 条的写法；
   若它不属于人工裁决，就说明为什么不用改，并在回执里贴 `STATE_GATES` 的判定依据。

**不许**为了让那条用例变绿而把它改成"跳过新增码"、也不许把 8 硬编成 `len(...)` 之外的弱断言——
条数要写实数，新增码必须真的被覆盖。

其余签收条件不变：5 条必测用例 + 定向回归全绿、`arch check` 无阻塞、`drawing.py` ≤ 1533、
`arch/ratchet.json` 未改、不写 Git/账本。做完把自评审跑到 `pass`，写 `STATUS: done`。
**报告交接**：`run_worker` 用 `codex -o` 把你的最后一条聊天消息写进 `report.md`，
所以最后一条消息必须是完整回执本体。
