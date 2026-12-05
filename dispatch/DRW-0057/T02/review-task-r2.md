角色：独立只读评审者（DRW-0057 / T02 第二轮回评）。对象：工作树里 T02 r3 的改动。**不跑测试套件**、不改文件、不写账本。

上一轮你判 `fail`：`dispatch/DRW-0057/T02/astra.md`（`P0=0 P1=2 P2=4`）；本轮 worker 按六条返工，回执 `report-r3.md`。我本机复跑：`tests.test_m10_runtime`+`test_supervisor_queue`+`test_supervisor_wake`+`test_next_stage` = **61 tests OK**；行数 `test_isolation.py` 143、`closure_model.py` 902、`closure.py` 1469、`doctor.py` 1380、`supervisor_wake.py` 400、`supervisor_close_packet.py` 60（均 ≤ 前值）。

请逐条判**是否关闭**（给文件与行号）：

1. **P1-1 必经门**：`src/codist/test_isolation.py` 的入口是否现在对**任意** `python*` + `-m unittest`（含 `-B`、`-O`、`-X utf8`、参数任意顺序）都装门；是否有用例证明 `python -B -m unittest` 会被拦截。
2. **P1-2 违规不得当合格证据**：隔离违规是否用独立退出码（或专用错误码）；收口对 `expect_exit != 0` 的 case 是否强制 `expect_code`/拒绝隔离违规；是否有用例证明"违规退出码不可能等于任何合格反例"。
3. **P2-1 子进程违规**：父测试是否确定性失败（标记文件或专用退出码被门断言），而不是靠 `check=True` 自觉。
4. **P2-2 c3 gaps**：M9 与活动图两条用例是否也比 `gaps`；"把缺口固定成 M17"是否已不可能通过。
5. **P2-3 c4 TLS**：是否断言 doctor 诊断前后进程内 TLS 验证设置与环境变量**未变**、仓外凭据读路径未变，并保留绕行断言。
6. **P2-4 写集偏离**：`tests/test_supervisor_wake.py` 本轮是否只有已获准的那处夹具改动；有没有新的、未申报的文件改动。

兜底：有没有放宽/删除既有断言、`skip`/`expectedFailure`、把生产逻辑挪进测试；有没有越权写 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`。

输出格式（严格）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <写明是否逐条判过六条 + 兜底>`

只读、不执行测试、不修改文件。
