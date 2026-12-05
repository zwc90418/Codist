P0: 0，P1: 0，P2: 0。未发现 P3。

1. **PASS：r6 P2 已关闭。**

   - `src/codist/closure_model.py:52-69` 的 `_READONLY_CLI` 已无 `codist.plan`。
   - `src/codist/closure_model.py:414-428` 将统一入口 `codist plan` 规范化为 `codist.plan`，随后因未登记而拒绝；消息包含“未登记为只读入口”。
   - `src/codist/closure_model.py:595-611` 会进一步生成“command 不能证明只读”。
   - `tests/test_m5b_checks.py:1920-1921` 同时覆盖：
     - `{python} -m codist plan`
     - `{python} -m codist.plan --check`
   - 因此两种命令都被拒绝并点名“只读”。

2. **PASS：未发现撤销 plan 后仍被特别放行且确认会写仓库的入口。**

   能力表在 `src/codist/closure_model.py:52-69`；关键只读路径静态证据如下：

   - `doctor`：`src/codist/doctor.py:147-171`，只读取诊断并输出。
   - `next`：`src/codist/next.py:622-645`，收集事实并输出。
   - `evaluate`：输出报告，未发现仓库写入。
   - `portability check`：`src/codist/portability.py:319-353`，扫描并输出。
   - `flow check`：`src/codist/flow.py:141-163`，只做模型判定。
   - `sources check,index`：`src/codist/sources.py:275-285,301-320`，只读取。
   - `milestones check,propose`：`src/codist/milestones.py:724-761`；`check` 使用 `verified_events()`，不进入确认写入段。
   - `prd check`：`src/codist/prd.py:99-116`，只校验。
   - `ledger verify`：`src/codist/ledger_store.py:169-179`，只扫描验证，不写 HEAD。
   - `drawing check --stage list`：`src/codist/drawing.py:813-837`，在写锁和 `_commit` 之前返回。
   - `drawing audit`：`src/codist/drawing_audit.py:161-184`，只读取审计输入。
   - `drawing registry rebuild --check`：`src/codist/drawing.py:1701-1717`，检查模式不写索引。
   - `arch check`：`src/codist/arch.py:70-78`。
   - `arch rebuild --dry-run`：`src/codist/arch_snapshot.py:216-217` 在写盘前返回。
   - `review_debt check`：`src/codist/review_debt.py:256-264`。
   - `prd_revision scan`：模块说明明确为只读扫描，`src/codist/prd_revision.py:17`。
   - `claims check`：`src/codist/claims.py` 的 `check` 分支只加载、校验、输出。
   - `scope_drift check`：`src/codist/scope_drift.py:221-238,246-264`。
   - `impact status,diff,check,prd-candidates`：`src/codist/impact.py:478-539`，均为读取、计算和输出。

3. **PASS：生产调用链仍只有一份判据。**

   - `src/codist/prd_checks.py:343-350` 在 acceptance 的同一遍历中调用 `check_cases_contract`。
   - `src/codist/prd_schema.py:184-190` 将判定委托给 `case_and_manual_policy`。
   - `src/codist/prd.py:99-116` 的 list/full 校验都进入同一套校验路径。
   - 未发现 AC-141 测试旁路、AC 豁免或旧版降级。

4. **PASS，附带不可证明项：**

   - `tests/test_m5b_checks.py` 的既有八类仍存在：`StepIntent`、`ComponentReqRefs`、`DeliverableIndex`、`CreatedCoverage`、`TechSubset`、`WiringReachability`、`Triggers`、`Legacy`。
   - 新的 `ManualPolicy` 从 `tests/test_m5b_checks.py:1674` 起追加；新增 import 在文件顶部。
   - `tests/test_audit_fixes.py` 的 `CasesContract`/`CasesExecution` 仍保留逐 case 退出码、路径、setup 阻断、执行事实、顺序和确定性收据断言。
   - 但由于禁止 Git 且没有施工前源码快照，**无法证明既有方法体逐字未改**；只能证明当前实现和断言没有明显弱化。最小修法若需更强证据，是提供施工前快照或审计 diff。

5. **PASS：已知红适配仍然具体。**

   - `tests/test_contract_e2e.py:359-380` 限定真实 PRD 的 exit 2、`E_AC_UNVERIFIABLE`、具体消息类别，并保留 `E_AC_UNREACHABLE` warning。
   - `tests/test_prd_fail_on.py:131-150` 点名 AC-40、manual 缺项和 `E_AC_UNREACHABLE`，不是接受任意失败。
   - `tests/test_m5b_checks.py`、`tests/test_audit_fixes.py` 未发现 `skipTest` 或 `expectedFailure`。
   - `tests/support.py:20-93` 对 `sample_block()` 使用深拷贝副本适配；`tests/test_prd_sample.py:28,36` 的黄金向量仍使用 `compliant=False`。

6. **PASS：`cases-nonportable` 诚实。**

   - `tests/fixtures/audit/cases-nonportable/build_case.py:17-31` 在运行时拼接盘符、冒号和反斜杠。
   - `README.md` 明确说明落盘文件保持可移植，只提供运行时反例形状。
   - `tests/test_audit_fixes.py:1081-1108` 独立构造同类反例并断言 `E_CMD_NOT_PORTABLE` 与准确路径；没有错误声称测试调用了该 helper。

7. **PASS：全量证据一致。**

   - `gates.log:49-58` 的 `01i–10i` 哈希与当前文件实算值一致。
   - `run/05-unittest-all.out:75-77` 为 `Ran 2592 tests ... OK`。
   - `run/03-prd-check.out` 共 40 行，开头即包含 `E_AC_UNVERIFIABLE`，对应 exit 2。
   - `03-prd-check.full.out` 实际解析为：
     - 190 条 finding 总计；
     - 117 条 `E_AC_UNVERIFIABLE` block；
     - 90 条 manual 缺项；
     - 27 条 command 边界；
     - 去重后 30 个 manual AC、26 个 command AC、56 个 AC；
     - 其余为 73 条 warning。
   - 这与 `propose.md:4-10` 的 117/56/30/26/27 完全一致。`08-claims.out` 为空文件，其 SHA-256 为标准空内容哈希。

CONCLUSION: pass