**P0: 0, P1: 1, P2: 0。CONCLUSION: fail。**

r2 的三个指定反例已修复，但同一只读判据仍漏掉已知写入口。其余修复按当前代码与文件证据可接受。此次未修改文件、未操作 Git、未运行测试套件；以下反例为静态推导。

**P1**

**1．只读限制尚未闭合。**

位置：[closure_model.py:420](/F:/codist/src/codist/closure_model.py:420)、[closure_model.py:452](/F:/codist/src/codist/closure_model.py:452)。

指定反例确已处理：[test_m5b_checks.py:1918](/F:/codist/tests/test_m5b_checks.py:1918) 包含三个拒绝案例，并断言 `E_AC_UNVERIFIABLE`、`/acceptance/0/verify/cmd` 和“只读”；实现的消息包含具体操作与完整命令。`registry rebuild --check` 有通过断言。

但仍有两个明确漏口：

- `{python} -m codist.drawing check drawings/DRW-0001.md --stage list --stage=full`：判定器只识别独立的 `--stage`，因此保留 `list` 并放行；实际 [drawing.py:1792](/F:/codist/src/codist/drawing.py:1792) 使用 argparse，最终阶段是 `full`。统一入口 `-m codist drawing …` 同样受影响。
- `{python} -m codist.arch rebuild`，以及 `{python} -m codist arch rebuild`：`rebuild` 不在写 token 集合中，也没有 arch 特判，最终返回 `None`。[arch.py:59](/F:/codist/src/codist/arch.py:59) 将其送入重建流程；[arch_snapshot.py:230](/F:/codist/src/codist/arch_snapshot.py:230) 明确写入并替换 `arch/REGISTRY.json`。

**级别理由：**都是仓库已有、可解析的写操作，单条只读判据实际没有拦住，延续 r2 的 P1。不能以“未知命令暂不拒绝”解释。

**最小修法：**让阶段解析覆盖实际 CLI 接受的参数形式及最后值语义；补齐 `arch rebuild` 的写入判定和 `--dry-run` 只读例外。增加上述两种入口的反例与只读正例，核对错误码、路径和操作点名。未知命令仍不拒绝不能证明只读；当前已知入口尚有漏判，因此不足以验收。

**PASS 项及证据限制**

2. **PASS：r2 P2-1 指定误判已关闭。**  
   [closure_model.py:63](/F:/codist/src/codist/closure_model.py:63) 先移除较长否定词组，再搜索正向标记。“不通过”不会留下“通过”；独立的“合法输入通过”仍会保留。[test_m5b_checks.py:1778](/F:/codist/tests/test_m5b_checks.py:1778) 覆盖三个单一判据、双判据拒绝及准确路径。就本轮词表和指定样例，未发现移除顺序吞掉独立正向标记；这仍是词面启发式，不能视为通用语义识别。

3. **PASS：计数及迁移建议已修正。**  
   解析完整 JSON 得到 **109 条 block、48 个不同 AC**；manual 为 **30 AC／90 finding**，command 为 **18 AC／19 finding**；`/acceptance/63/verify/cmd` 出现两次，对应 AC-64。另有 73 条 `E_AC_UNREACHABLE`，未混入上述计数。  
   [propose.md:36](/F:/codist/dispatch/DRW-0016/T01/propose.md:36) 已限定仅保留 manual 的条目不改 kind；第 59 行明确反对 AC-43 保留 manual，也否定“版式观感”作为充分理由。第 102、105 行保留归档段、current 为空、连续两次切段、退出码及不产生新段的检查。AC-43 的条件句仍可删去以免误读，但不再构成原来的实质矛盾。

4. **PASS：退出码收据与追加更正可接受，但不能证明历史过程。**  
   [gates.log:3](/F:/codist/dispatch/DRW-0016/T01/run/gates.log:3) 起共 11 条非 ANNOTATION 行，均含 `exit/out/sha256/cmd`。08 文件长度为 0，实算 SHA-256 为 `e3b0c442…b855`，与空内容及日志一致。  
   第 13 行明确披露旧 03 摘要失效，第 14 行给出更正摘要；原始完整输出的摘要也吻合。按 [prompt.md:85](/F:/codist/dispatch/DRW-0016/T01/prompt.md:85) 对日志的 append-only 规则，这种明确追加更正不单列 P2。**当前快照只能确认旧行仍在，不能独立证明它从未被改写，也不能证明每行由哪个进程追加。**可以确认相关退出码均被记录为 0；不能把文件复核称为独立观察到了历史进程退出。

5. **PASS：生产调用链仍共用判据。**  
   [prd.py:82](/F:/codist/src/codist/prd.py:82) → [prd_checks.py:278](/F:/codist/src/codist/prd_checks.py:278) → 第 357 行 → [prd_schema.py:198](/F:/codist/src/codist/prd_schema.py:198)。验收遍历发生在 list/full 分流返回之前；未见 AC-141 的测试专用旁路或已注册 PRD 豁免。结构错误提前拒绝不属于放行。

6. **PASS（当前内容）；无法证明逐字未改。**  
   八个既有类仍存在；[CasesContract:1094](/F:/codist/tests/test_audit_fixes.py:1094) 的五个方法、[CasesExecution:1280](/F:/codist/tests/test_audit_fixes.py:1280) 的八个方法仍检查退出码、路径、未执行事实、setup 阻断、顺序及收据一致性，未见当前断言空化。没有施工前文件快照，且本轮禁止 Git，**不能证明只追加了 import／末尾新类，也不能证明方法体逐字未变**。共享 `sample_block()` 的变化还会影响既有测试输入。

7. **PASS：已知红适配仍有具体约束。**  
   [test_ledger_busy_real.py:112](/F:/codist/tests/test_ledger_busy_real.py:112) 要求 PRD 退出 2、指定错误码、manual 缺项，并排除锁错误；ledger verify 仍须退出 0。[test_contract_e2e.py:389](/F:/codist/tests/test_contract_e2e.py:389) 限定已知冲突消息类别，其他相关测试保留具体退出码和 finding 断言，并非任意失败即可。所核对适配中未见新增可执行的 skip／expectedFailure。  
   [support.py:34](/F:/codist/tests/support.py:34) 修改深拷贝；黄金摘要和哈希在 [test_prd_sample.py:28](/F:/codist/tests/test_prd_sample.py:28) 继续使用 `compliant=False`。

8. **PASS：不可移植夹具处理诚实。**  
   [build_case.py:17](/F:/codist/tests/fixtures/audit/cases-nonportable/build_case.py:17) 在运行时拼接盘符、冒号和反斜杠；落盘源码不含完整绝对路径，README 与此一致。现有 CasesContract.c4 自行构造同类反例；未发现它消费该生成器，不能声称生成器本身已有测试消费证据。

9. **PASS：当前输出与摘要对齐。**  
   [05-unittest-all.out:75](/F:/codist/dispatch/DRW-0016/T01/run/05-unittest-all.out:75) 为 `Ran 2592 tests in 387.767s`，第 77 行为 `OK`。03 截断文件与完整输出前 40 行一致，中文可读，并可见 `E_AC_UNVERIFIABLE`。01／02／04／05／06／07／08／09／10 的实算哈希均匹配日志，03 匹配追加的 03b；输出与记录退出码无明显矛盾。退出码的历史真实性限制同第 4 项。

**CONCLUSION: fail**