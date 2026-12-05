**P0: 0, P1: 1, P2: 1。CONCLUSION: fail**

r4 点名的命令已修复，但只读判定仍可被错误的入口识别绕过。本轮仅静态审查、JSON 解析及哈希比对；未修改文件、未操作 Git、未运行测试套件。

**P1：只读判定没有确认 `-m` 是 Python 实际执行入口**

位置：[closure_model.py:452](/F:/codist/src/codist/closure_model.py:452)。

代码用 `tokens.index("-m")` 搜索任意位置的 `-m`，忽略前面的执行参数。以下验收命令会被判为只读：

```text
{python} -c open('readonly-probe.txt','w').close() -m codist.doctor
```

证据：

- 判定器找到尾部 `-m codist.doctor`；该模块登记为 `None`，最终放行。
- [prd_checks.py:586](/F:/codist/src/codist/prd_checks.py:586) 的可移植性检查也不会拒绝这条相对路径命令。
- [closure.py:232](/F:/codist/src/codist/closure.py:232) 按空白拆分并替换解释器；Python 实际执行 `-c` 后的表达式，后面的 `-m codist.doctor` 只是参数。
- [closure.py:311](/F:/codist/src/codist/closure.py:311) 对第二个参数不是 `-m` 的命令返回“不隔离”；执行路径在第 457 行。

**级别理由：**延续 r4 的 P1——写操作被当成只读判据接受，且与“`-c` 一律拒绝”的实现说明矛盾。以上为静态推导，未执行写入反例。

**最小修法：**先验证实际启动形式，再查询能力表；可先只接受明确的 `{python} -m <module> …` 前缀，拒绝 `-c`、脚本入口及无法证明的前置参数。补充该反例的政策函数与生产门禁断言。

**P2：能力表包含不存在的入口，嵌套子命令也未完全关闭**

位置：[closure_model.py:52](/F:/codist/src/codist/closure_model.py:52)、[closure_model.py:490](/F:/codist/src/codist/closure_model.py:490)。

- `codist.flow inbox` 被允许，但 [flow.py:99](/F:/codist/src/codist/flow.py:99) 实际只定义 `check`、`dispatch`、`note`，没有 `inbox`。
- `codist.arch diff` 被允许，但 [arch.py:41](/F:/codist/src/codist/arch.py:41) 只定义 `check/register/rebuild`。
- 当前不存在 `codist.review`、`codist.findings`、`codist.rules` 模块，不能证明其已登记能力确实只读。
- `drawing registry` 仅在 `action == "rebuild"` 时要求 `--check`，因此 `registry bogus` 或缺少 action 也会通过政策检查。

**级别理由：**尚未证明这些不存在的入口会写，但“登记即已证明只读、未知子命令拒绝”的边界没有落实。

**最小修法：**删除尚无实现证据的登记；将 registry 的允许形态明确限定为 `rebuild --check`，其他 action 拒绝，并增加能力表与实际 CLI 的一致性检查。

**逐项结论**

1. **PASS（r4 指定反例）；整体只读边界仍有上述 P1。**  
   [closure_model.py:469](/F:/codist/src/codist/closure_model.py:469) 后的分支会拒绝 `review_placeholder wake`、`sources baseline --wr`、`dsh_bridge new`、`--sta=full`、无 `--dry-run` 的 `arch rebuild` 及 `plan --che`。  
   `--stage=full --stage list`、`arch rebuild --dry-run`、`registry rebuild --check` 通过。[测试矩阵](/F:/codist/tests/test_m5b_checks.py:1916) 已补充相关组合及 `缺 --dry-run` 断言。

2. **P1/P2，见上述发现。**  
   正常启动形式下，registry 的 `--check` 分支在写入前返回：[drawing.py:1723](/F:/codist/src/codist/drawing.py:1723)；arch 的 dry-run 在写入前返回：[arch_snapshot.py:228](/F:/codist/src/codist/arch_snapshot.py:228)。  
   [milestones propose](/F:/codist/src/codist/milestones.py:760) 与 [sources index](/F:/codist/src/codist/sources.py:295) 确实只读取并打印。`flow inbox` 不存在；`review render --check` 只能确认政策放行条件，无法核对实际实现。  
   现有写入口如 `flow dispatch/note`、`impact record --write`、`milestones confirm`、`sources init/baseline`、`drawing amend/close/reopen`、`prd register/confirm` 均不在允许集合内，直接调用会被拒绝。

3. **PASS：生产调用链只有一份政策判据。**  
   [prd.py:82](/F:/codist/src/codist/prd.py:82) → [prd_checks.py:357](/F:/codist/src/codist/prd_checks.py:357) → [prd_schema.py:198](/F:/codist/src/codist/prd_schema.py:198)。list/full 都经过该调用，未发现 AC-141 的测试专用旁路、存量豁免或降级。

4. **PASS（当前断言）；无法证明逐字未改。**  
   八个既有类仍在；[CasesContract](/F:/codist/tests/test_audit_fixes.py:1094) 的五个方法与 [CasesExecution](/F:/codist/tests/test_audit_fixes.py:1280) 的八个方法仍检查退出码、错误路径、未执行事实、setup 阻断、顺序及确定性收据，未见断言空化。  
   没有施工前源码快照，且本轮禁止 Git，**不能证明只追加了 import/末尾新类，也不能证明方法体逐字未改**。共用 `sample_block()` 的适配确实改变了既有测试输入。

5. **PASS：已知红适配仍有具体约束。**  
   [test_contract_e2e.py:378](/F:/codist/tests/test_contract_e2e.py:378) 要求 exit 2、block 仅为 `E_AC_UNVERIFIABLE`，并限定政策消息类别；锁测试还排除 `E_LEDGER_BUSY`。不是任意红都算通过，但没有冻结全部 110 条 finding。  
   核对的适配文件中未见生效的 skip/expectedFailure。[support.py:34](/F:/codist/tests/support.py:34) 只改深拷贝；[黄金向量](/F:/codist/tests/test_prd_sample.py:28) 仍使用 `compliant=False`。

6. **PASS：不可移植夹具处理诚实。**  
   [build_case.py:17](/F:/codist/tests/fixtures/audit/cases-nonportable/build_case.py:17) 在运行时拼接盘符、冒号和反斜杠；落盘源码不含完整机器路径，README 与此一致。CasesContract.c4 自行构造同类反例，不能据此声称它消费了该生成器。

7. **PASS：当前证据全部对齐。**  
   [gates.log:27](/F:/codist/dispatch/DRW-0016/T01/run/gates.log:27) 的 `01g–10g` 十个输出哈希全部匹配；03 完整输出的 `raw_sha256` 也匹配。
   - [05:75](/F:/codist/dispatch/DRW-0016/T01/run/05-unittest-all.out:75)：`Ran 2592 tests in 389.598s`，第 77 行 `OK`。
   - 03 恰为完整输出前 40 行，含 `E_AC_UNVERIFIABLE`；日志记录 exit 2，其余九项记录 exit 0。
   - 08 为零字节，匹配空内容 SHA-256。
   - 完整 JSON：110 block、49 AC；manual 为 30 AC／90 finding，command 为 19 AC／20 finding，AC-64 出现两次。19 条 command AC 与题述一致。
   - [propose.md:19](/F:/codist/dispatch/DRW-0016/T01/propose.md:19) 计数一致；AC-13 说明缺模块，AC-43 建议迁 cases，AC-06/66 保留具体切段判据。

这些比对证明当前文件与记录一致，不能独立证明历史退出码或日志从未被改写。

**CONCLUSION: fail**