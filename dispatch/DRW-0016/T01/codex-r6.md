**P0: 0, P1: 0, P2: 1。r5 两项已关闭，但发现另一处只读边界遗漏。**

本轮仅静态审查、解析既有 JSON、实算文件 hash；未修改文件、未运行测试套件、未操作 Git。

**P2：`plan --check` 特判仍允许创建或修改仓库锁文件**

位置：[closure_model.py:463](/F:/codist/src/codist/closure_model.py:463)、[plan.py:57](/F:/codist/src/codist/plan.py:57)、[ledger_store.py:434](/F:/codist/src/codist/ledger_store.py:434)。

证据链：

- `_readonly_violation` 对完整 `--check` 返回 `None`，接受 `{python} -m codist.plan --check`。
- `plan.main` 在判断 `args.check` 前执行 `with Ledger(root).locked()`。
- 锁实现使用 `os.O_RDWR | os.O_CREAT` 打开 `ledger/.lock`；文件为空时执行 `os.write(fd, b"\0")`，结束时只关闭、不删除。

因此，在上游输入齐全、`ledger/` 存在而 `.lock` 缺失或为空时，该“只读”命令会写仓库。此入口是能力表之外仍保留的特别放行分支，**不在第 3 项枚举的 16 个模块中**。

定级为 P2：这是基础设施副作用的边界遗漏，未发现业务账本损坏。最小修法是先撤销该特别放行；若需保留，则实现不创建、不写入文件且保持并发一致性的检查路径，并覆盖缺失、空锁文件两种情况。

**逐项核对**

1. **PASS——r5 P1 已关。**  
   [closure_model.py:450](/F:/codist/src/codist/closure_model.py:450) 明确要求前两项为 `{python}`、`-m`。题述 `-c … -m`、脚本入口、`-B` 和其他前置参数均被拒。  
   [test_m5b_checks.py:1934](/F:/codist/tests/test_m5b_checks.py:1934) 收录了该反例；1953–1956 行断言 `E_AC_UNVERIFIABLE`、`/acceptance/0/verify/cmd`、消息含“只读”。脚本、`-B` 未分别列入矩阵，其拒绝结论来自代码分支。

2. **PASS——r5 P2 已关。**  
   [能力表](/F:/codist/src/codist/closure_model.py:52) 已删除所列不存在入口。`registry` 在 [484 行](/F:/codist/src/codist/closure_model.py:484) 同时要求 `action == "rebuild"` 和完整 `--check`，故 `bogus`、缺 action 均拒绝。  
   [正例矩阵](/F:/codist/tests/test_m5b_checks.py:1968) 保留 `registry rebuild --check`、`arch rebuild --dry-run`；缺 action 未单列测试，但实现明确拒绝。

3. **PASS——题列模块及子命令未发现仓库写入路径。**  
   已核对全部所列入口。关键条件成立：[drawing list](/F:/codist/src/codist/drawing.py:911) 在注册写入前返回；[registry check](/F:/codist/src/codist/drawing.py:1713) 不取写锁并提前返回；[arch dry-run](/F:/codist/src/codist/arch_snapshot.py:228) 在写盘前返回。  
   [sources index](/F:/codist/src/codist/sources.py:295)、[milestones propose/check](/F:/codist/src/codist/milestones.py:760) 只读取、校验和打印。额外发现的 `plan --check` 问题见上述 P2。

4. **PASS——生产判据只有一份。**  
   调用链为 [prd.validate_machine](/F:/codist/src/codist/prd.py:82) → [check_semantics](/F:/codist/src/codist/prd_checks.py:278) → [check_cases_contract](/F:/codist/src/codist/prd_checks.py:357) → [case_and_manual_policy](/F:/codist/src/codist/prd_schema.py:198)。list/full 都经过该链；未见 AC-141 测试专用旁路或存量豁免。

5. **PASS——当前断言有效；无法证明逐字未改。**  
   八个既有类仍在。[CasesContract](/F:/codist/tests/test_audit_fixes.py:1094) 的五个方法、[CasesExecution](/F:/codist/tests/test_audit_fixes.py:1280) 的八个方法仍断言退出码、错误路径、执行事实、setup 阻断、顺序及确定性收据，未见空断言。  
   **没有施工前源码快照，且禁止 Git，不能证明仅追加 import/末尾新类，也不能证明方法体逐字未改。** `sample_block()` 适配确实改变了部分既有测试输入。

6. **PASS——已知红有具体约束，但不能声称完全没有 skip。**  
   [test_contract_e2e.py:378](/F:/codist/tests/test_contract_e2e.py:378) 限定 exit 2、block 码及 AC-141 消息类别；[test_prd_fail_on.py:147](/F:/codist/tests/test_prd_fail_on.py:147) 还点名 AC-40、manual 缺项与 unreachable，并非任意红都通过，但未精确冻结全部 115 条 finding。  
   [support.py:34](/F:/codist/tests/support.py:34) 仅修改深拷贝；[黄金向量](/F:/codist/tests/test_prd_sample.py:28) 仍用 `compliant=False`。未见相关 `expectedFailure`；[test_contract_e2e.py:207](/F:/codist/tests/test_contract_e2e.py:207) 存在“缺少 Git”条件 `SkipTest`。本次全量回执未报告 skipped。

7. **PASS——`cases-nonportable` 说明与实现一致。**  
   [build_case.py:17](/F:/codist/tests/fixtures/audit/cases-nonportable/build_case.py:17) 运行时拼接盘符、冒号和反斜杠，落盘源码不含该绝对路径字面量。[CasesContract.c4](/F:/codist/tests/test_audit_fixes.py:1152) 自行构造同类反例并断言 `E_CMD_NOT_PORTABLE` 与精确路径；不能据此宣称测试调用了目录中的 helper。

8. **PASS——最终证据一致。**  
   [gates.log:38](/F:/codist/dispatch/DRW-0016/T01/run/gates.log:38) 的 `01h–10h` 十个 hash 全匹配，03 的 `raw_sha256` 也匹配。03 记录 exit 2，其余记录 exit 0；08 为零字节并匹配空内容 hash。  
   [05:75](/F:/codist/dispatch/DRW-0016/T01/run/05-unittest-all.out:75) 为 `Ran 2592 tests in 403.302s`，77 行为 `OK`。03 恰为完整输出前 40 行，包含 `E_AC_UNVERIFIABLE`。JSON 实算如下，与 [propose.md:19](/F:/codist/dispatch/DRW-0016/T01/propose.md:19) 及其 54 个 AC 清单完全一致：

   | 类别 | AC 数 | block 数 |
   |---|---:|---:|
   | manual | 30 | 90 |
   | command | 24 | 25 |
   | 合计 | 54 | 115 |

   AC-64 命中两类问题；新增 AC-18/21/23/26/41 均已列出。hash 比对证明当前文件与记录一致，不能独立证明历史退出码或日志从未改写。

**CONCLUSION: fail**