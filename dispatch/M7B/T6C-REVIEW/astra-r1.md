VERDICT: CHANGES-REQUESTED  
P0: 0  P1: 2  P2: 1  P3: 0

## P0/P1（必须修）
- [P1] `drawings/DRW-0022.md:3729` — rev2 除了替换 C-19，还改了独立验收字段 `tasks[5].expected[5].assert`（X-06）：原来要求真实 M7B 的 `closure check` 退出 0，现在改为临时根上的 `DebtDue.test_c3` 退出 0。两者不是同一事实；后者实际检查的是 M1 夹具（`tests/test_gate_decoupling.py:420`）。按本轮“只改 C-19 证据”的边界，这是**唯一额外的机器字段改动**；任务拆分、scope、forbidden、wiring、handover 和其他 C-xx 均未变。最小修法：保留 C-19 的非自指命令，通过官方 `amend` 恢复 X-06 对真实 M7B 外部终验的要求；不要原地改已注册的 rev2。外部门已实际通过，不需要重新设计收口判据（`dispatch/M7B/T6C/gates/09-closure.json:1147`）。
- [P1] `dispatch/M7B/T6C/gates/01-full-suite.out:41` — 新归档的全量输出有 **14 处**本机用户目录绝对路径，违反 `AGENTS.md:100` 的“仓库内不写机器路径”。最小修法：把归档中的本机临时目录前缀替换为 `<TEMP>`，注明仅路径已脱敏；保留原始测试数量、耗时和退出结果，不必重跑全量。

## P2/P3
- [P2] `src/codist/closure.py:40` — **历史测量可以保留，但必须标明口径。** 3454 tests / 1132.752s 有旧收据（`dispatch/M7B/T5/full-suite.out:364`）；本轮是 **3455 tests / 1202.525s**（`dispatch/M7B/T6C/gates/01-full-suite.out:155`），1800s 是本轮耗时的 **1.49685 倍**，不是注释所写的 `>1.5x`。最小修法：区分“选取 1800s 时的历史测量”和“本轮终验”，同步标明 `tests/test_closure_idempotent.py:154` 的 1132s 是历史防回退基线。无需调高常量：派工明确要求全量上限为 1800s，硬性的 1.5 倍要求针对 GateLiveness（`dispatch/M7B/T6C/prompt.md:13`、`dispatch/M7B/T6C/prompt.md:17`）；120s 对 68.7s 满足该要求，`_evidence_timeout()` 的分流说明也正确（`src/codist/closure.py:45`）。

**其余核验**
- **真实根阶段：不是放宽断言。** `tests/test_next_stage.py:246` 仍逐项锁定 M8、无当前图纸、两套阶段选择均为 `drawing`、无可派任务、首图动作和完整 `blocked_by` 列表。动作文字来自 `src/codist/next_model.py:165`，阻塞文字来自 `src/codist/next.py:564`；阶段变化对应 `ledger/current.jsonl:310` 的 M7B 收口事件。
- **超时断言不是恒真。** 对 `tests/test_closure_idempotent.py:157`、`tests/test_closure_idempotent.py:160` 直接调用测试方法，仅在内存替换常量：`120/1800 → PASS`；`30/1800 → FAIL（30 < 103）`；`120/600 → FAIL（600 < 1698）`。两种回退能各自独立变红。
- **评审债自洽。** 按原顺序比较 26 项，只有第 26 项 DRW-0022 的 `reason/status` 改变，另有顶层 `updated_at` 更新（`reviews/REVIEW-DEBT.json:337`、`reviews/REVIEW-DEBT.json:345`）。两处真实根测试仍检查债表，预期未清为零（`tests/test_review_debt.py:57`、`tests/test_review_debt_retro.py:1095`）；golden 纳入 rev2 记录，总数 51→52（`tests/fixtures/slice-digest/history-golden.json:365`、`tests/fixtures/slice-digest/history-golden.json:388`、`tests/fixtures/slice-digest/history-golden.json:446`）。
- **账本与投影一致。** 对提交中的账本字节验证得到 `append_only=True`、`new lines=3`、`verify_events=310`。`ledger/current.jsonl:308` 起依次为 `review.requested`、`drawing.validated`、`milestone.closed`，字段与哈希链通过校验；独立计算的 rev2 图纸哈希及 JSON 字节哈希均匹配 seq309。`drawings/REGISTRY.json:1` 与账本重建一致；`docs/closure/M7B.json:1047` 的摘要、seq310 和 `closed` 状态匹配；`docs/PROGRESS.md:215` 正确反映 rev2 / seq309，且 `plan --check` 确认与派生内容一致（`dispatch/M7B/T6C/gates/10-plan.out:1`）。
- **指定禁改面未触碰。** `git diff --exit-code 032eabc..a8957ae -- prd arch drawings/DRW-0016.md dispatch/M7B/OPS-LOG.md` 无输出、退出 0。TODO 仅改 M7B 节的 `docs/TODO.md:1103`、`docs/TODO.md:1105`、`docs/TODO.md:1111`。
- **rev1 归档不是 R9 的双写路径。** 基线正文和 `drawings/archive/DRW-0022.rev1.md:1` 的 Git blob 完全相同，均为 `8ed344deb5d658842048fdf286eff410a002a236`。读取器按所需 revision 和登记哈希选正文，不会把 rev1 当成活跃 rev2（`src/codist/impact_cone_inputs.py:46`）。用途已记在 `dispatch/M7B/T6C/report.md:57`，`reviews/REVIEW-DEBT.json:337` 也明确“rev1 只读，不重开”；应保留作历史复核，不设退役日期，也不更新快照正文。

## 未能核验
- **历史写入进程的排他性。** `dispatch/M7B/T6C/report.md:16`、`dispatch/M7B/T6C/report.md:57` 记载了官方命令；账本、哈希、注册表和 `plan --check` 均支持该记录。但提交结果不能单独证明当时只有这些 CLI 写过文件，尤其不能仅凭字节一致反推出一定执行过 `plan --write`。未发现手工改写的反证，不列 finding。