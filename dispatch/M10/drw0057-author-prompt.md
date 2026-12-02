# 图纸候选起草合同：DRW-0057（M10A 收口器图）

本班职责：**只起草一张图纸候选** `dispatch/DRW-0057/DRW-0057.candidate.md`，让它通过 `codist.drawing check --stage list`。**不写实现代码、不改任何 src/ 与 tests/ 文件、不注册、不写账本**。图纸注册由督导执行。

**候选必须放在 `dispatch/DRW-0057/` 下，不许放 `drawings/`**：`drawings/*.md` 会被 `review_debt.known_artifacts` 当成已注册图纸，未注册的候选放进去会让 `closure check` 报 `E_REVIEW_DEBT_COVERAGE`（已实测踩过）。

## 0. 先读（全部只读）

1. `docs/M10-BACKLOG.md`——为什么 M10A 还差这四条：`codist.closure check --milestone M10A` 的缺口是 **REQ-193 / REQ-196 / REQ-197 / REQ-198**（对应 AC-219 / AC-222 / AC-223 / AC-224），另有 `E_TEACHING_MISSING: docs/teaching/M10A.json`。
2. `reqdiscuss/codist/2026-11-29-m10-release.md` 的 `#12`、`#15`、`#16`、`#18` 四节（需求来源）。
3. `prd/PRD-0001.md` 机器块里的 `REQ-193`、`REQ-196`、`REQ-197`、`REQ-198` 与 `AC-219`、`AC-222`、`AC-223`、`AC-224` 原文（**逐字读**）。
4. `drawings/DRW-0054.md`——**格式模板**（`codist-drawing` 机器块、tasks/steps/deliverables/expected、写集与 ratchet 声明）。
5. `docs/teaching/M9.json`——教学材料形状（`codist/teaching@1`：`increments` / `rerun` / `debt` / `zero_hits`）。
6. `arch/ratchet.json` 与 `arch/line_limit`（400）：确认你打算动的每个 `src/codist/*.py` 当前行数与锚点。

## 1. 图纸内容要求

- `milestone`: `M10A`；`entry`: `T01`。
- `prd` 钉：`PRD-0001` rev **52**、hash `8b10072bd2171fd01043e8e3a922247ba716b01545ec5fb5bbe186ac0dab97c7`。
- `arch` 钉：`ARCH-0001` rev **57**、hash `be0257f77b7767de20e55d6b1bb30f1e66c4d157bb4afaefff85426558f77978`。
- `scope.req_refs`: `REQ-193`、`REQ-196`、`REQ-197`、`REQ-198`；`scope.ac_refs`: `AC-219`、`AC-222`、`AC-223`、`AC-224`。
- 任务按四块职责拆，**一个任务只认一条 AC**：
  - `T01` → `AC-219`（仪式命令化：`amend --apply` 搬正本并补两条激活、`--at` 未来容差、`rebind` 三类与 `--apply` 只做机械重算、`drawing check` 只读、`wait` 有界、agy EOF 有界重试、`E_LEDGER_BUSY` 重试、遗留唤醒包归档）。
  - `T02` → `AC-222`（收口摘要可复跑：同树两次逐字相等、测试隔离门、`stage=close` 包给真实命令与真实缺口、doctor 只诊断 TLS）。
  - `T03` → `AC-223` + `AC-224`（到期债逐条对账与四笔单列；发布卫生：LICENSE/CHANGELOG/README、仓根清理、PROGRESS 识别已收口、Q6 四批 `git show --stat` 核对；**并产出 `docs/teaching/M10A.json`**）。若一个任务压不下两条 AC，就拆 `T03`/`T04`，但每条 AC 必须有唯一认领任务。
- 17 条 case 的 `cmd` 必须逐字照抄（测试文件尚不存在，方法名不得改写）：
  - `tests/test_m10_rituals.py` / `Rituals`：`test_amend_apply`、`test_future_event_rejected`、`test_rebind_three_classes`、`test_check_no_side_effect`、`test_bounded_channel_startup_transient_retries`
  - `tests/test_m10_runtime.py` / `RuntimeDefects`：`test_digest_reproducible`、`test_test_isolation_gate`、`test_close_packet_not_hardcoded`、`test_tls_diagnosed_not_fixed`
  - `tests/test_m10_debt.py` / `DebtClearance`：`test_prd_check_green_at_close`、`test_each_due_debt_disposed`、`test_batch_due_shift_rejected`、`test_four_urgent_debts_require_separate_settlement`
  - `tests/test_m10_hygiene.py` / `Hygiene`：`test_release_files_present`、`test_progress_recognizes_closed`、`test_root_clean`、`test_q6_four_commits_precede_first_drawing_registration`
- 写集精确到文件；**每个被改的 `src/codist/*.py` 在图纸里写明"净变化 ≤ 0"**（先量实测行数，与 `arch/ratchet.json` 锚点对照）；若某处非增不可，写明需要多少行并在图纸里单列，由督导先记额度再派工。新建模块 ≤ 400 行。测试文件不受行限，但要在 `writes` 里列全。
- 禁写：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`（候选与回执除外）、`drawings/REGISTRY.json`。
- 图纸里写清两条退出条件：① `codist.closure check --milestone M10A` 必须从当前 43 条缺口清零；② `docs/teaching/M10A.json` 是交付物，不是事后补档。

## 2. 必须自证（把命令与退出码原样写进回执）

1. `py -X utf8 -m codist.drawing check dispatch/DRW-0057/DRW-0057.candidate.md --root . --stage list` → 只允许出现"缺占位/评审记录"这一类**预期**缺口；布局、schema、scope、pin、写集冲突一律不得出现。把完整输出贴进回执。
2. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → **exit 0**（当前全绿，不得新增红）。
3. 行数：`py` 用本地 Python 3.12（`py` 可能没有注册解释器，可用 `& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"`），逐个数你打算改的文件，写进回执表。

## 3. 回执

`dispatch/M10/drw0057-draft-report.md`：结论先行 → 四个任务与四条 AC/17 条 case 的对应表 → 行数预算（实测值 + 锚点 + 净变化）→ `drawing check --stage list` 与 `arch check` 的命令与退出码 → `docs/teaching/M10A.json` 放在哪个任务的 deliverable → 未动项确认。
