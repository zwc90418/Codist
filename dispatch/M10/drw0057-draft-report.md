# DRW-0057 rev1 候选起草回执

**结论：候选已落在 `dispatch/DRW-0057/DRW-0057.candidate.md`，未注册。** `drawing check --stage list` 实测 exit 2，唯一 finding 是 `E_PLACEHOLDER_MISSING`；无布局、schema、scope、pin 或写集冲突。`arch check` exit 0。下一步由督导取得 DRW-0057 rev1 对应的合规独立评审记录，重跑只读门，再按授权注册。未创建占位或评审记录。

## 任务、AC 与 17 条 case

| 任务 | 唯一认领 | 步骤与逐字复核的测试方法 |
| --- | --- | --- |
| T01 仪式命令化 | REQ-193 / AC-219 | C-01–C-05，`tests.test_m10_rituals.Rituals` c1–c5：`test_amend_apply`、`test_future_event_rejected`、`test_rebind_three_classes`、`test_check_no_side_effect`、`test_bounded_channel_startup_transient_retries` |
| T02 收口可复跑、隔离与诊断 | REQ-196 / AC-222 | C-06–C-09，`tests.test_m10_runtime.RuntimeDefects` c1–c4：`test_digest_reproducible`、`test_test_isolation_gate`、`test_close_packet_not_hardcoded`、`test_tls_diagnosed_not_fixed` |
| T03 到期债与四笔单列 | REQ-197 / AC-223 | C-10–C-13，`tests.test_m10_debt.DebtClearance` c1–c4：`test_prd_check_green_at_close`、`test_each_due_debt_disposed`、`test_batch_due_shift_rejected`、`test_four_urgent_debts_require_separate_settlement` |
| T04 发布卫生、Q6、教学 | REQ-198 / AC-224 | C-14–C-17，`tests.test_m10_hygiene.Hygiene` c1–c4：`test_release_files_present`、`test_progress_recognizes_closed`、`test_root_clean`、`test_q6_four_commits_precede_first_drawing_registration` |

独立只读核对：`5 + 4 + 4 + 4 = 17`；对应 PRD rev52 机器块的全部 `cmd` 与 `expect_exit` 完全相同。四个任务写集互斥，`created`、`modified` 与 `writes` 逐文件一致；四份测试文件均在对应任务写集。PRD 钉 rev52、ARCH 钉 rev57，两个哈希均与合同逐字一致。17 条行为测试尚待施工，未执行。

## 行数预算

本地 Python 3.12.9 `read_text(...).splitlines()` 逐文件实测，大纲外另以 PowerShell `[IO.File]::ReadAllLines(...).Length` 交叉复量，结果一致。锚点取 `arch/ratchet.json`；「—」表示无表项、通用行限 400，不是允许把当前文件涨到 400。

| 任务 | 文件 | 实测 | 锚点 | 净变化 |
| --- | --- | ---: | ---: | ---: |
| T01 | `src/codist/drawing.py` | 1650 | 1650 | ≤ 0 |
| T01 | `src/codist/ledger_store.py` | 413 | 413 | ≤ 0 |
| T01 | `src/codist/ledger.py` | 143 | — | ≤ 0 |
| T01 | `src/codist/next_model.py` | 407 | 407 | ≤ 0 |
| T01 | `src/codist/supervisor.py` | 400 | — | ≤ 0 |
| T01 | `src/codist/channel_adapter.py` | 475 | 475 | ≤ 0 |
| T02 | `src/codist/closure.py` | 1476 | 1476 | ≤ 0 |
| T02 | `src/codist/closure_model.py` | 906 | 906 | ≤ 0 |
| T02 | `src/codist/supervisor_wake.py` | 400 | — | ≤ 0 |
| T02 | `src/codist/doctor.py` | 1380 | 1380 | ≤ 0 |
| T03 | `src/codist/plan_inputs.py` | 230 | — | ≤ 0 |
| T04 | `src/codist/plan_model.py` | 547 | 547 | ≤ 0 |
| T04 | `src/codist/plan_render.py` | 290 | — | ≤ 0 |

新模块当前均不存在，各自硬顶 **400 行**：T01 `src/codist/drawing_rituals.py`、`src/codist/rebind.py`；T02 `src/codist/test_isolation.py`、`src/codist/supervisor_close_packet.py`；T03 `src/codist/closure_debt.py`。现稿未申请增长额度；施工若无法净零，须先给出逐文件增量并由督导记额度后再派工。测试不限行。

## 实测命令与完整输出

`py` 在本机无已注册解释器；用仓外临时 Python 3.12 虚拟环境供 `py` 启动，模块从工作树 `src` 加载，禁写 `.pyc`。未修改仓库配置。

`py -X utf8 -m codist.drawing check dispatch/DRW-0057/DRW-0057.candidate.md --root . --stage list` → **exit 2**

```text
E_PLACEHOLDER_MISSING /: DRW-0057 rev1 既没有占位（DRW-0057.rev1.placeholder.json）也没有评审记录（DRW-0057.rev1.review.json）：注册前必须落一条
  fix: 写 reviews/<id>.rev<n>.placeholder.json（用 codist.review_placeholder），或补该版本的评审记录
```

`py -X utf8 -m codist.arch check arch/ARCH-0001.md` → **exit 0**

```text
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

架构警告与候选写入前相同，无新增红项。

## 教学交付与未动项

- `docs/teaching/M10A.json` 是 **T04/D-14** 的 `deliverable`，列在同任务 `created` 和 `writes`，必须先交付、再收口。图纸也明确要求 `codist.closure check --milestone M10A` 从合同所给 43 条缺口清至 `gaps=[]` 且 exit 0；本班未执行里程碑收口，不宣称该目标现已满足。
- 本班只新增候选和本回执；未改 `src/`、`tests/`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/` 或注册表。只读门运行前后关键保护文件 SHA-256 一致。未签名、未注册、未写账本、未提交，未清理仓根或补做 Q6 提交。
