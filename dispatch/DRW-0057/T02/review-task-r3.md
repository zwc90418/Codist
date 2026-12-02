角色：独立只读评审者（DRW-0057 / T02 第三轮回评）。对象：工作树里 T02 r4 的改动。**不跑测试套件**、不改文件、不写账本。

上一轮你判 `fail`：`dispatch/DRW-0057/T02/astra-r2.md`（`P0=0 P1=2 P2=1`）。本轮 worker 按三条返工，回执 `report-r4.md`。我本机复跑：四个套件 `test_m10_runtime`+`test_supervisor_queue`+`test_supervisor_wake`+`test_next_stage` = **64 tests OK**；C-07 单跑 `Ran 1 test OK`。

请逐条判**是否关闭**（给文件与行号）：

1. **P1-2 复发（align 放行违规）**：`src/codist/closure.py` 的 `_ac_passed` 在 `command`/`cases` 分支是否都过同一个 `isolation_violation` 判据；这个判据是否**只有一处实现**（`align` 与 `case_results` 共用，不是复制两份）；有没有**经 align 路径**的反例用例，且"退出码与错误码都匹配但属违规回执"确实被判不合格。
2. **新 P1（嵌套自检污染外层）**：故意触发的隔离拒绝、且被内层正确断言为拒绝时，外层运行是否不再被判违规；而"被验命令自称成功却发生过拒绝"是否仍让外层失败。判据是行为不是文案——请指出哪条用例分别证明这两个性质。
3. **P2（选项保真）**：`-W error` 是否被保留原语义；不支持选项是否**明确拒绝**（有错误码），不再静默丢弃；是否有对应用例。

兜底三项：
- 有没有放宽/删除既有断言、`skip`/`expectedFailure`、把生产逻辑挪进测试；
- 被改既有 `src/codist/*.py` 是否净 ≤0（自己量：`closure.py`、`closure_model.py`、`test_isolation.py`、`doctor.py`、`supervisor_wake.py`、`supervisor_close_packet.py`）；
- 有没有超出已授权写集的改动（写集 = 原 T02 清单 + `tests/test_supervisor_queue.py` + `tests/test_supervisor_wake.py`）。

输出格式（严格）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <写明是否逐条判过三条 + 兜底三项>`

只读、不执行测试、不修改文件。
