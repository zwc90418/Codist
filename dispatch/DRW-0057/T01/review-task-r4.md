角色：独立只读评审者（DRW-0057 / T01 第四次验收，只判一条）。**不跑测试套件**、不改文件、不写账本。

上一轮（`dispatch/DRW-0057/T01/astra-r3.md`）判 `fail`，只剩一条：`P0=0 P1=0 P2=1`，缺"启动恢复遇**非争锁错误**（如 EIO）零重试"的反例。worker 称只新增 `tests/test_m10_rituals.py:294` 一条用例、未改实现（回执 `dispatch/DRW-0057/T01/report-r4.md`）。

请只判三件事：

1. **用例是否真的能杀死错误实现**：逐条核对它是否断言了 (a) 取锁/追加只尝试一次、(b) 零延时（没有 sleep/退避）、(c) 原异常实例原样传出（不是被包装/吞掉）、(d) 账本文件集与字节不变。特别判：若把 `EIO` 也纳入重试，这条用例会不会仍然绿（例如它只断言"最终抛出"而没数尝试次数）。
2. **有没有动实现或放宽别处**：`src/codist/supervisor_loop.py` 与 `src/codist/ledger_store.py` 本轮是否被改（若改了，是否只为让用例通过而改语义）；有没有 `skip`/`expectedFailure`/删断言。
3. **兜底**：`tests/test_m10_rituals.py` 现在共 11 条（我本机跑 `Ran 11 tests OK`），被改的既有 `src/codist/*.py` 是否仍净 ≤0。

输出格式（严格）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <写明是否判过上述三项>`

只读、不执行测试、不修改文件。
