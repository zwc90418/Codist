# DRW-0016 rev4 只读评审（r1）

你是只读评审者。只做静态复核，**不要运行测试套件**（`py -m unittest discover` 会挂很久），
不要修改任何文件。仓库 `F:\codist`，工作树里是待注册的 rev4（`drawings/DRW-0016.md`，`revision: 4`）。

## 本轮要做什么

rev4 是 `--reason scope` 的一版，合同要求 14 项改动（原文见 `dispatch/DRW-0016/rev4/prompt.md`）：

1. 图级 `prd` 与 **12 个** `tasks[].traces.prd` 全部换 PRD-0001 rev31
   （`f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d`）；
   `architecture.arch` 换 ARCH-0001 rev17（`aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c`）。
2. 12 个 `prerequisite` 的 `prd_registered(PRD-0001,30)` → `31`。
3. `revision` 3→4；「22 条 AC」→「23 条 AC」；§1 `ac_refs` 说明改成
   `AC-132…AC-141（10 条）+ AC-152…AC-164（13 条），共 23 条`；其余旧计数同步。
4. `scope.ac_refs` 与 T01 `traces.ac_refs` 都在 AC-140 之后加 AC-141（只加一处会 `E_TRACE_AC_UNCOVERED`）。
5. T01 边界扩到 command/manual：标题、§3 任务表、`authority_of` 与 `closure_model` / `prd_schema`
   的模块职责都要点明。
6. T01 新增交付物 D-08：`tests/test_m5b_checks.py`、`kind=artifact`、`infrastructure.owner=T01`，
   **不用 `created`**（文件是既有的）。
7. T01 删掉 C-01（`closure check` 自指，`src/codist/closure.py:438` 的 `_is_closure_run` 只按命令身份
   记 `self_skipped`，换 milestone 也拿不到证据），并从 `done_when.evidence` 移除；§5 与 `must_not`
   各写一条「不得把 `closure check` 本身写成步骤命令」。
8. T01 新增 C-05：`{python} -m unittest tests.test_m5b_checks.ManualPolicy`，green/exit 0，
   `expect` 逐条点名 `AC-141/c1…c5`，`do` 写清 command/manual 的五种形态，并进 `done_when.evidence`。
9. T01 的 `expected` 补 X-03（`run: C-05`），`done_when.fail` 与 `must_not` 各补一条 AC-141 反例。
10. T02 对齐 c1…c6：C-01 的 `action`/`do`/`expect` 三处、X-01、`done_when.fail`、D-04 `shape`
    （shape 点名 `test_c5_incomplete_axes_rejected` / `test_c6_pass_with_notes_registrable` 由施工轮补）。
11. T02/C-05 的 `do` 从「读 PRD rev30」改为 rev31。
12. T07 补 REQ-127 主体边界；T08 把「逐字节可复现」限定为「同一输入快照下报告本身的校验与序列化」。
13. §5 整段重写：删掉 AC-132/c5 的「PRD 文本债」；写四处调整；写 **AC-22/26/27/28/40/41/42/43/46/47/48/73
    由 DRW-0019 承接，owner=supervisor、到期=M6 收口前，本图不认领**；写 EP-03 的
    `closure check --milestone M6` 只作入口登记、不作为 M6 收口证据。
14. `dispatch/DRW-0016/dry-run.md` 追加 `## rev4 干跑（2026-11-12）`，绑定 rev4 与注册后
    `drawing_hash` 前 8 位，链接 `dispatch/DRW-0016/rev4-dryrun/report.md`，逐条写采纳/不采纳 + 理由。

## 已知的两处「合同字面 vs 机器判据」偏差（请重点审）

1. **EP-03**：合同第 13 条字面要求「EP-03 的 `closure check --milestone M6` 只作入口登记」。
   但删掉 C-01 后：
   - `E_WIRING_UNWALKED` 要求 `created_by`（T01）或其下游有步骤执行 EP-03 的 `invoke`；
   - `E_E2E_MISMATCH` 要求 `invoke` 与 `e2e.cmd` 同签名；
   - 而把 `closure check` 写回步骤又违反第 7 条的自指禁令。
   
   所以实现把 EP-03 的 `invoke` 与 `e2e` 都换成 `{python} -m unittest tests.test_audit_fixes.CasesExecution`
   （C-03 真的跑它），`closure check --milestone M6` 只保留在 W-07/W-08 的 `negative` 与 §5 说明里。
   请判断这是否是最小、诚实的处置；有没有更好的写法（例如删 EP-03/W-07、或改成引用形式），
   以及 §5 是否把「不作为 M6 收口证据」写清。
2. **T01 `must_not` 上限 5 条**：既有 4 条 + 合同要求的 closure 与 AC-141 各一条 = 6 条，
   `codist.drawing_task.MAX_MUST_NOT = 5`。实现把既有第 1 条与第 4 条（都是「部分 case 不算整条通过 /
   只认领一条 case」）合并成一条，再各加一条新禁令。请判断合并是否丢了原有语义。

## 请回答

1. **14 项是否逐项落实、逐项可指认？** 给文件:行；缺哪项、哪项只改了一半。
2. **pin 与 scope 是否一致？**
   - 图级 `prd`、12 个 `traces.prd` 是否逐字段相等（`check_traces` 的要求）？
   - `scope.ac_refs` 是否 23 条、T01 `traces.ac_refs` 是否含 AC-141、union 是否等于 scope？
   - `prerequisite` 是否 12 个都到 31？
3. **AC-141 的判据是否与 PRD rev31 对齐？**
   - `prd/PRD-0001.md` 的 AC-141 是 5 条 cases，命令指向 `tests.test_m5b_checks.ManualPolicy.test_*`；
     C-05 用类级目标 `tests.test_m5b_checks.ManualPolicy`、`expect` 点名 c1…c5，是否足够？
   - D-08 用 `infrastructure.owner=T01` 而不是 `created` 是否正确？
   - `drawing check` 不做方法级 AST（类级目标），这个已知边界是否已在 §5/收据里说清？
4. **T02 的 c1…c6 是否对齐 PRD rev31？**
   - `prd/PRD-0001.md` 的 AC-132 是 6 条 cases，c5 = 缺 type/mode/stage 任一轴的 @1 被拒，
     c6 = 合法 @2 的 pass-with-notes 可注册；C-01 的 action/do/expect、X-01、fail、D-04 是否都到 c1…c6？
   - 有没有 false-green 风险被文字掩盖（本图不写 tests/，但判据必须诚实）？
5. **C-01 删除是否彻底？**
   - T01 里是否还有 `closure check` 步骤、`done_when.evidence` 是否还有 C-01、`expected` 是否还有绑 C-01？
   - 删除后 EP-03/W-07 的处理是否如 §5 所述，且没有把 `closure check` 留成收口证据？
6. **T07/T08 的 rev31 措辞是否正确、是否比 PRD 强/弱？**
   - T07 是否覆盖「评审者只读、worker 只 propose/argue、request/tick/argue/waive 由督导经 codist.review
     按同一能力表落账」？
   - T08 是否只承诺「同一输入快照下报告本身的校验与序列化」，没有承诺重新评审或跨快照？
7. **§5 的 12 条横切 AC 去向是否正确？**
   - 列出的 AC 是否正好是 22/26/27/28/40/41/42/43/46/47/48/73 这 12 条？
   - owner=supervisor、到期=M6 收口前、本图不认领，是否写清？
8. **scope amend 有没有越界或漏改？**
   - 是否只应新增 AC-141、pin、T01/T02/T07/T08 的上述文字与 D-08/C-05，不应改 milestone、
     任务 id、其它 AC 的认领或其它任务的 `expected`/`traces`？
   - 有没有把「判据迁就实现」的地方（例如为了让检查过而删断言、把反例改成正例）？
9. **机器可过性**：除 `--stage list` 已 pass 外，是否还有明显会在 `amend`（`_full_findings`/`strict`）
   阶段被拒的项？请只做静态推理，不要跑测试套件。

## 输出

按 P0 / P1 / P2 / P3 列 findings；每条给文件:行、为什么、最小修法。P0/P1/P2 之外不要展开长文。
不要运行测试套件，不要改文件。若某一项没有 finding，用一行「无」带过。
