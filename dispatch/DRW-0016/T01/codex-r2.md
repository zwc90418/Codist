**P0: 0, P1: 1, P2: 3，另有 P3: 1。CONCLUSION: fail。**

r1 的具体反例已有修复，账本断言已收紧；但只读限制仍漏掉已知写入口，c1 新增了否定措辞误判。已知红适配总体属于如实记录冲突，未发现生产侧存量豁免。

本次未修改文件、未调用 Git、未运行测试套件。以下反例均为静态代码推导，未执行写命令。

**P1**

1. **只读限制仍会放过已知写命令（问题 2）。**

   位置：[closure_model.py:408](/F:/codist/src/codist/closure_model.py:408)。

   `_write_operation` 使用 `cmd.split()`、精确 token 匹配及第一个 `--stage`。以下命令都不会产生只读拒绝：

   - `{python} -m codist plan`：绕过仅识别 `codist.plan` 的特判；统一入口实际转发到 plan，默认执行写入，见 [plan.py:83](/F:/codist/src/codist/plan.py:83)。
   - `{python} -m codist.drawing check drawings/DRW-0001.md --stage list --stage full`：检查认第一个 `list`，CLI 的 argparse 最终采用 `full`。
   - `{python} -m codist.drawing registry rebuild`：`rebuild` 不在闭集，也不触发 `check` 特判；生产实现明确默认写回，见 [drawing.py:1765](/F:/codist/src/codist/drawing.py:1765)。

   **级别理由：**这些是仓库已有、可解析的写入口，不是需要猜测副作用的未知程序。可移植性、模块存在性及 docstring 都不能补上只读判据。

   **最小修法：**归一化统一入口与模块入口，按实际生效参数判定；拒绝冲突参数或正确解析最后值；补齐 `registry rebuild` 的只读条件。增加上述反例并断言错误码、路径和操作名称。未知命令可以另有评审机制，但当前实现不能把“未命中”称为已证明只读。

**P2**

1. **c1 子串匹配把单一否定判据误判为两个判据（问题 1）。**

   位置：[closure_model.py:450](/F:/codist/src/codist/closure_model.py:450)、[test_m5b_checks.py:1778](/F:/codist/tests/test_m5b_checks.py:1778)。

   “输入校验不通过”同时命中正向 `通过` 和反向 `不通过`，因此被拒为“两个判据”。这实际只有一个否定结论。规则不是所有含“通过/拒绝”的文字都拒绝，但存在明确过宽边界。

   r1 的“合法输入通过；非法输入被拒”现在确实会被拒；新增测试检查了唯一错误码及 `AC-141/合法/非法/两个判据`，**没有检查该反例的 finding 路径**。路径断言目前出现在另一条 cases 反例中。

   **最小修法：**避免正反匹配区间重叠，处理否定上下文；补单一否定、单一肯定和真正双判据的对照测试，并补 `/acceptance/0/verify/cmd` 断言。

2. **propose 的迁移建议仍有矛盾，部分替代命令丢失原判据（问题 4）。**

   位置：[propose.md:36](/F:/codist/dispatch/DRW-0016/T01/propose.md:36)、[propose.md:100](/F:/codist/dispatch/DRW-0016/T01/propose.md:100)。

   新增“应迁 cases”确实改善了 AC-25/33 等条目，但 §2.1 仍统一要求“不改 `verify.kind`”；AC-43 仍提供“文档结构观感”的 manual 补法。这与后面的机器检查建议冲突。

   另外，AC-06 建议切段后仅运行 `ledger verify --full`，AC-66 又写“同 AC-06”。账本完整性通过并不能证明：

   - AC-06：存在归档段且 current 为空；
   - AC-66：空 current 连续切段两次均退出 0，且不产生新段。

   **级别理由：**这是待实施补丁建议的语义遗漏，尚未成为生产放行，因此评 P2。

   **最小修法：**“不改 kind”仅适用于真正保留 manual 的条目；可自动化条目取消伪 manual 的 why 建议。迁移后逐项保留原判据，明确记录两次退出码、归档集合及 current 状态。AC-43 的“六档状态”来自原 steps，本身不算编需求。

3. **证据文件缺少本轮退出码收据，不能完成全部验收确认（问题 9）。**

   位置：[prompt.md:101](/F:/codist/dispatch/DRW-0016/T01/prompt.md:101)、[receipt.md:11](/F:/codist/dispatch/DRW-0016/T01/receipt.md:11)、[08-claims.out](/F:/codist/dispatch/DRW-0016/T01/run/08-claims.out)。

   `run/01…10` 未记录进程退出码，任务目录未见对应 `gates.log`；现有 receipt 仍是 11-08 的旧收据。尤其 `08-claims.out` 是空文件，单凭空输出无法证明命令完成并退出 0。

   **最小修法：**由执行工具记录命令、实际退出码、输出路径与摘要；已有执行器回执可直接引用。无法恢复的退出码不得人工补猜。

**P3**

1. **冲突数量把 findings 数当成去重 AC 数。**

   位置：[propose.md:13](/F:/codist/dispatch/DRW-0016/T01/propose.md:13)。

   对现有完整 JSON 日志计数：**109 条 block、48 条不同 AC**。其中 manual 为 30 条 AC／90 条 finding；command 为 **18 条 AC／19 条 finding**，AC-64 同时命中两类。最小修法是修正“49 条 AC／19 条 command AC”及相关标题。

其余逐项核对：

| 问题 | 判定 | 核对结果 |
|---|---|---|
| 1．r1 P1-1 | **P2** | 指定反例已拒，码和点名有断言；仍有上述误判及路径断言缺口。 |
| 2．r1 P1-2 | **P1** | [test_m5b_checks.py:1893](/F:/codist/tests/test_m5b_checks.py:1893) 确认检查 `E_AC_UNVERIFIABLE`、`rotate`、只读；整体限制仍有上述漏判。 |
| 3．r1 P1-3 | **PASS** | [test_ledger_busy_real.py:112](/F:/codist/tests/test_ledger_busy_real.py:112)：PRD 精确断言 2＋指定码＋manual 缺项；ledger 独立断言 0；两者排除 stderr 锁错误。原放宽已关闭。 |
| 4．r1 P2 | **P2** | 已区分迁移形态，但建议尚未统一，部分替代命令不能验证原文。 |
| 5．生产调用链 | **PASS** | `prd.validate_machine:82` → `check_semantics:278` → `_check_acceptance_refs:357` → `check_cases_contract:198`。调用位于 list/full 分流之前；没有测试专用旁路或存量豁免。 |
| 6．已知红适配 | **PASS（当前断言）** | cli_exit、m5_gates、prd_fail_on 都要求指定退出码和冲突内容；contract_e2e 还限制全部 block 的码及消息类别。artifact_closure 保留完整错误码列表断言；support 仅适配测试副本，黄金向量使用 `compliant=False`。三个 audit fixture 保留身份／重签场景。未发现可执行的 skip/expectedFailure。 |
| 7．既有类与 C-03/C-04 | **PASS（当前内容）** | 八个既有类仍有实际正反断言；CasesContract 五方法、CasesExecution 八方法仍检查码、路径、执行事实及副作用。**没有施工前快照，不能证明逐字未改**；共享 sample 的变化也会改变既有测试输入。 |
| 8．不可移植夹具 | **PASS** | [build_case.py:19](/F:/codist/tests/fixtures/audit/cases-nonportable/build_case.py:19) 确实运行时拼接盘符。未找到测试消费者；现有 CasesContract.c4 自行构造同类反例。作为说明性生成器可接受，不能声称该生成器已被测试消费。 |
| 9．全量证据 | **P2** | [05:75](/F:/codist/dispatch/DRW-0016/T01/run/05-unittest-all.out:75) 确为 `Ran 2592 tests in 409.963s`，随后 `OK`。03 前 40 行可见指定 block 码；01/02 为 OK，04/06 为 pass，07/09/10 为成功内容，08 为空。**这些输出与预期相符，但实际退出码未被独立确认。** |

“已知红”适配没有把真实 PRD 改绿，也没有允许任意错误码通过；可以认定是在记录现存冲突。它不能证明 AC-141 的边界实现已经完整，也不能代替缺失的执行收据。

**CONCLUSION: fail**