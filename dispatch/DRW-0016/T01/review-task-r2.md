# 只读评审任务 r2：DRW-0016 / T01（rev4）AC-141 边界（修 r1 的 P1/P2）

你是独立评审者。**只读审查**，不要修改文件，**不要跑测试套件**（会挂死/超时）。
工作区 `F:\codist`，Python 3.12。施工范围：`src/codist/`、`tests/`、
`dispatch/DRW-0016/T01/`；不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、
`reviews/`、`docs/`、`dispatch/` 其它目录；不 Git。

## r1 的结论与本轮修法

r1 文件：`dispatch/DRW-0016/T01/codex-r1.md`（P0: 0，P1: 3，P2: 1，fail）。
本轮只修这 4 条，其余结论不动：

1. **P1：c1 用测试目标数量替代判据数量。**
   - `closure_model._two_criteria_findings` 的 `command` 分支增加文字判据：
     criterion 同时出现「合法通过」（通过/成功/合法/放行）与「非法拒绝」
     （拒绝/被拒/失败/不通过/非法）→ 拒并点名两侧措辞。
   - `tests/test_m5b_checks.py::ManualPolicy.test_two_criteria_rejected` 增加
     r1 点名的反例：criterion 只写“合法输入通过；非法输入被拒”，只点名一个
     测试入口时也必须被拒。
2. **P1：`command` 的只读限制没有实现。**
   - 新增 `closure_model._write_operation`：命中写 token（rotate/append/recover/
     register/confirm/resign/write/--write/init/amend/close/reopen/record/merge/
     waive/argue/tick/request/scaffold）、`codist.plan` 缺 `--check`、
     `codist.drawing check` 缺 `--stage list`、`codist.review render` 缺
     `--check` → 拒并点名 token。
   - `ManualPolicy.test_single_readonly_command_accepted` 增加反面：
     `{python} -m codist.ledger rotate --force` 必须拒，消息点名 `rotate` 与“只读”。
   - 只读判定仍是“已知写操作闭集 + 明确写开关”；未知命令不因为“没命中写 token”
     被当成已证明只读，它仍要过可移植性/可解析性/评审（见 `_write_operation`
     docstring）。
3. **P1：`test_ledger_busy_real` 放宽了无关的账本校验。**
   - 已拆开：`prd check` 精确断言 exit 2 + `E_AC_UNVERIFIABLE` +
     `manual 验收缺`；`ledger verify --full` 仍严格断言 exit 0；两者都只排除
     `E_LEDGER_BUSY`。
4. **P2：propose 把可机器检查的条目说成“机器判不了”。**
   - `propose.md` 新增“形态建议”列：AC-25/33/34/57/58/59/60/61 等建议迁
     `cases`/`command`，真正需要人的（AC-15/17/45 等）才保留 `manual`。
   - 说明 AC-141 真正的缺口不是 4 条 manual，而是 **30 条 manual + 19 条 command**
     （109 条 block）；新增第 5 节逐条给出 19 条 command 的修法。

## 新增的已知冲突（请判断是否诚实）

接上 AC-141 后，`py -m codist.prd check prd/PRD-0001.md` 的真实结果是
**109 条 block / 49 条 AC**：

- 30 条 manual 缺 why/judge/due（90 条）；
- 19 条 command 违反“单条只读判据”：7 条写操作、12 条一条 criterion 同时写正反
  两面（AC-64 两类都命中）。

为了全量套件绿，若干**断言真实 PRD 为绿**的测试改成断言“已知红”（exit 2 +
`E_AC_UNVERIFIABLE`）；生产代码没有按 AC/版本/注册状态豁免或降级。请判断这是
“如实记录已知冲突”还是“变相放行”。

## 必读文件

- `src/codist/closure_model.py`（`_two_criteria_findings`、`_write_operation`、
  `_readonly_findings`、`case_and_manual_policy`）。
- `src/codist/prd_schema.py`（`check_cases_contract`）。
- `src/codist/prd_checks.py`（`VERIFY_OPTIONAL`、`_check_acceptance_refs`）。
- `tests/test_m5b_checks.py`（末尾 `ManualPolicy` 与 helper；既有 8 个类）。
- `tests/test_ledger_busy_real.py`（r1 P1 的修法）。
- `tests/support.py`（`sample_block(compliant=True)` 为什么补 manual/换只读命令；
  `compliant=False` 如何守住黄金向量）。
- `dispatch/DRW-0016/T01/propose.md`（P2 的修法）。
- `dispatch/DRW-0016/T01/run/01…10`（本轮证据；`03` 预期 exit 2，`05` 是
  `Ran 2592 tests ... OK` 的当前全量日志）。

## 请逐条回答（每条给 P0/P1/P2/P3 或 PASS）

1. r1 的 P1-1 是否真关：r1 给的“合法输入通过；非法输入被拒”反例现在是否被拒？
   断言是否检查了码/路径/点名内容，而不是只检查“调用没抛错”？有没有为了过这条
   而把 c1 写成对任意含“通过/拒绝”的 criterion 都放行/都拒绝的过宽规则？
2. r1 的 P1-2 是否真关：`{python} -m codist.ledger rotate --force` 是否被拒并点名
   `rotate`/“只读”？`_write_operation` 的写 token 与 `drawing/check`、`plan`、
   `review render` 特判是否有明显漏判（尤其写操作藏在别的 token/参数里）？
   未知命令仍不拒——这是否足以称为“只读限制已实现”，还是仍应 P1/P2？
3. r1 的 P1-3 是否真关：`prd check` 与 `ledger verify --full` 是否已分开断言，
   各自的退出码/输出/锁错误断言是否精确，有没有重新变宽？
4. r1 的 P2 是否真关：`propose.md` 是否区分了“可机器检查”与“真人工判断”？
   是否仍把 AC-25/33/43 这类可自动化条目硬写成 manual 的 why？补丁建议是否
   与 AC 原文一致、没有编需求？
5. 生产调用链是否仍只有一份判据：`prd check` 的 list/full 是否都走
   `check_cases_contract`？有没有新增的“测试里调、默认门禁不调”旁路？
6. 已知红适配：逐处检查被改的既有测试（`test_cli_exit`、`test_contract_e2e`、
   `test_ledger_busy_real`、`test_m5_gates`、`test_prd_fail_on`、
   `test_artifact_closure`、`tests/support.py`、3 个 audit fixture）。有没有
   把“真实 PRD 必须绿”的断言改成“随便红都行”？有没有 `skip`/`expectedFailure`？
7. 既有 8 类与 C-03/C-04：`tests/test_m5b_checks.py` 的 8 个既有类是否只被追加
   import/末尾新类影响；`CasesContract`/`CasesExecution` 的方法体与断言有没有
   被改弱？如无法证明逐字未改，请明说。
8. `cases-nonportable` 是否仍诚实：运行时构造、落盘可移植、说明与代码一致；
   有没有测试消费者，没有是否可接受？
9. 全量证据：`run/05-unittest-all.out` 是否 `Ran 2592 tests ... OK`；`run/03`
   是否 exit 2 且前 40 行能看到 `E_AC_UNVERIFIABLE`；`run/01/02/04/06…10` 是否
   exit 0（看输出尾部/文件内容，不要重跑）？

## 输出格式

按严重度分组，每条写位置（file:line）、证据（代码/断言原文摘要）、为什么是该级别、
最小修法。P0 = 安全/数据损坏/门禁被绕过；P1 = 判据没真判、生产门禁没接、断言
被改弱、存量豁免；P2 = 边界遗漏、错误码/点名不足、可维护性问题；P3 = 文案/风格。
没有 P0/P1/P2 时明确写 `P0: 0, P1: 0, P2: 0`，P3 可列可不列。
最后给 `CONCLUSION: pass` 或 `CONCLUSION: fail`。
