# 任务：DRW-0016 **rev4** 注册（pin 换 31/17 + 认领 AC-141 + 去掉永不可能通过的 C-01 + T02 对齐 c1…c6）

你是本仓库的施工 worker。本文件是你的合同。**先读 `dispatch/DRW-0016/rev4-dryrun/report.md`**（干跑报告，
已按 REQ-44 在注册前完成），它给出的缺口清单与行号就是本轮的改动依据；本合同的判断与它冲突时以本合同为准，
并在 `report.md` 里写清为什么。

## 0 环境与硬规矩

- 仓库根 `F:\codist`，`py` 3.12；每条命令前设 `$env:PYTHONPATH='src'`、`$env:PYTHONIOENCODING='utf-8'`。
  PowerShell 不用 heredoc，多行脚本写 `dispatch/DRW-0016/rev4/*.py` 再跑。
- **允许写**：`drawings/`、`reviews/DRW-0016.*`、`dispatch/DRW-0016/rev4/**`、`dispatch/DRW-0016/dry-run.md`、
  `ledger/`（只经 CLI）、`docs/PROGRESS.md`（只经 `py -m codist.plan --write`）。
- **不许写**：`prd/`、`arch/`、`src/codist/`、`tests/`、`docs/MILESTONES.draft.md`。不许 `git add/commit`。
- 缺口只 `propose(repair | fix-only | continue)`；不许改判据迁就实现。
- 必须自己发起 codex 只读评审（`-m gpt-6-astra`、`model_reasoning_effort="high"`、`-s read-only`、stdin 传提示、
  评审者不跑测试套件），P0/P1/P2 修完复审直到清零。
- 收尾留 `dispatch/DRW-0016/rev4/receipt.md` 与 `report.md`（`STATUS: done` 开头）。

## 1 事实基线（不要猜）

- PRD-0001 **rev31**，`prd_hash = f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d`（ledger seq233）。
- ARCH-0001 **rev17**，`arch_hash = aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c`（seq234）；
  MILESTONES 已到 rev22（seq235）。
- AC-132 现在是 c1…**c6**：c5 = 缺 type/mode/stage 任一轴的 `@1` 必须被拒；c6 = 合法 `@2` 的
  `pass-with-notes` 必须可注册。测试方法名 `test_c5_incomplete_axes_rejected` / `test_c6_pass_with_notes_registrable`
  由 T02 施工轮补，**本轮不写 tests/**。
- REQ-115 有两条 AC：AC-139 与 **AC-141**，rev3 只认领了 AC-139。

## 2 必改（14 项，逐项都要在收据里给出行号）

1. **pin**：图级 `prd` 与 **12 个** `tasks[].traces.prd` 全部换成 rev31 / 上面的 prd_hash
   （`check_traces` 要求与被图级逐字段相等）；`architecture.arch` 换成 rev17 / arch_hash。
2. **prerequisite**：12 个任务的 `prerequisite` 里的 `prd_registered(PRD-0001,30)` 全部改成 `31`。
3. **计数**：`revision` 3→4；正文与表格里「22 条 AC」→「23 条 AC」；§1 的 `ac_refs` 说明改成
   `AC-132…AC-141（10 条）+ AC-152…AC-164（13 条），共 23 条`；其余出现旧计数的行一并同步。
4. **scope**：`scope.ac_refs` 加 `AC-141`（放在 AC-140 之后）；**同时**在 T01 的 `traces.ac_refs` 加 `AC-141`
   （只加 scope 会 `E_TRACE_AC_UNCOVERED`）。
5. **T01 边界扩到 command/manual**：任务标题、§3 任务表、`authority_of`（或等价字段）与相关模块职责里
   点明 T01 同时负责「cases 契约」与「command / manual 边界判定」。
6. **T01 新增交付物 D-08**：`name: tests/test_m5b_checks.py`、`kind: artifact`、
   `infrastructure{owner: "T01", reason: ...}`。**不要**用 `created`（文件是既有的，`created` 会被当成新建）。
   理由写在 shape 里：AC-141 的 5 条 case 落在既有 M5B 文件里新增 `ManualPolicy` 类。
7. **T01 删掉 C-01**（repair，不是改命令）。原因：`closure.py:438` 的 `_is_closure_run` 只要 argv 里出现
   `-m codist.closure` 就记 `self_skipped`，与 `--milestone` 无关——把它改成 M5C 仍然是自指，永远拿不到证据。
   AC-140 的执行面证据已由 C-04（`CasesExecution` 的 c1…c8）与历史收口收据（M5C seq229）承担。
   同时把 C-01 从 `done_when.evidence` 移除，并在 §5 与 `must_not` 各写一条：
   「不得把 `closure check` 本身写成步骤命令」。
8. **T01 新增 C-05**：`{python} -m unittest tests.test_m5b_checks.ManualPolicy`，`intent=green`、
   `expect_exit=0`，`expect` 里**逐条点名** `AC-141/c1 AC-141/c2 AC-141/c3 AC-141/c4 AC-141/c5`；
   `do` 写清 command/manual 边界的五种形态；把 C-05 加进 `done_when.evidence`。
9. **T01 的 expected 补 X-03**（`run: C-05`，断言五种形态各自的结论）与 **`done_when.fail` / `must_not`**
   各补一条 AC-141 反例（例：把「合法通过」与「非法拒绝」塞进同一条 command；manual 缺 why/judge/due 仍通过）。
10. **T02 对齐 c1…c6**：`action`/`do`/`expect` 三处统一为 c1…c6，`do` 点明 c5=缺三轴 `@1` 拒绝、
    c6=合法 `@2` 带 `pass-with-notes` 可注册；`expected` 的 X-01、`done_when.fail`、D-04 的 `shape`
    同步（shape 里点名两个新方法由施工轮补）。
11. **T02/C-05 的文字**：`do` 里「读已注册 PRD rev30 的机器块」改成 rev31。
12. **T07 / T08 的措辞跟上 PRD rev31**：T07 补 REQ-127 的主体边界（评审者只读、worker 只写账本外的
    propose/argue、request/tick/argue/waive 由督导经 `codist.review` 按同一能力表落账）；
    T08 把「逐字节可复现」限定为「同一输入快照下报告本身的校验与序列化」。
13. **§5 已知边界整段重写**：删掉 AC-132/c5 的「PRD 文本债」（rev31 已修）；写清本轮的四处调整
    （去自指 C-01、认领 AC-141、T02 到 c1…c6、pin 换 31/17）；写清 **AC-22/26/27/28/40/41/42/43/46/47/48/73
    由新图 DRW-0019 承接**，owner=supervisor、到期=M6 收口前，本图不认领；写清 EP-03 的
    `closure check --milestone M6` 只作入口登记、不作为 M6 收口证据。
14. **干跑记录**：在 `dispatch/DRW-0016/dry-run.md` 追加一节 `## rev4 干跑（2026-11-12）`，绑定
    `rev4` 与注册后的 `drawing_hash` 前 8 位，链接 `dispatch/DRW-0016/rev4-dryrun/report.md`，
    并逐条写「采纳 / 不采纳 + 理由」（例如为什么不采纳「用 unittest 包装 closure 跑 M5C」而是直接删步）。

## 3 注册流程（顺序不能换）

1. 改 `drawings/DRW-0016.md`（正文 + 机器块），`py -m codist.drawing check drawings/DRW-0016.md --stage list`
   → 必须 `pass`（贴原始输出）。
2. 评审占位：`reviews/DRW-0016.rev4.placeholder.json`（形状照 rev3 那份，`created_by=supervisor`，
   hash 与待注册内容一致，`target_milestone=M6`，`reason`/`prompt` 齐）。
3. codex 只读评审（至少一轮；有 P0/P1/P2 就修完再复审）。
4. 注册：`py -m codist.drawing amend --reason scope --of 3`。**注意**：`amend` CLI 仍缺 `--now`
   （已知工具缺口），本轮沿用 rev3 的做法——用 `dispatch/DRW-0016/rev3/amend_with_clock.py` 同款入口
   在进程内注入时钟（`--now` 取真实当前时间），并在收据里如实写明「用的不是 CLI 的 `--now`」。
   影响面 hold 由通道④的既有授权（`arch/grants/GRANT-M5C-M6-2026-11-12.json`，scope 含 DRW-0016/M6）
   放行；若被拒，贴原文并 `propose(repair)`，不要自造授权。
5. 写 `drawings/DRW-0016.rev4.json` 快照 + 更新 `drawings/REGISTRY.json`（与 rev2/rev3 同形）。
6. `py -m codist.plan --write`（PROGRESS 里 DRW-0016 应显示 rev4）；`py -m codist.impact status` 留原文。
7. 复跑 `py -m codist.drawing check drawings/DRW-0016.md --stage list` 与 `py -m codist.prd check prd/PRD-0001.md --stage list`
   （后者用来确认 AC-141 的 case 解析没被本图改动带坏）。

## 4 明确不做

- 不写 `tests/`（ManualPolicy、ReviewRecord c5/c6 都是后续施工轮的事；本图只声明）。
- 不认领那 12 条横切 AC，不出 DRW-0019（下一轮）。
- 不动 `src/`、不动 `amend` 的 `--now` 缺口（单独一轮修）。
- 不动 ADR / ARCH / MILESTONES / PRD。

## 5 收据与报告

`receipt.md`：#1 证据表（命令 / 退出码 / 摘要）、#2 十四项改动逐项落点（行号 + 一句话）、
#3 注册事实（`drawing.validated` seq、revision=4、`drawing_hash`）、#4 与干跑报告的差异处置、
#5 未证明/残留（AC-141 与 AC-132/c5、c6 的测试仍待施工轮；`amend --now` 缺口；12 条横切 AC 去向）。
`report.md`：`STATUS: done` + 6–8 条要点 + 末行「自评审：codex-r*.md（只读，未跑测试套件）」。
