角色：独立只读评审者（DRW-0057 / T02 施工验收）。对象：工作树里 T02 的实际改动。**不运行测试套件**、不改文件、不写账本。

任务来源：`drawings/DRW-0057.md` 的 T02（`REQ-196` / `AC-222`，四条 case：c1 可复跑摘要、c2 测试隔离门、c3 close 包不硬编码、c4 doctor 只诊 TLS）。回执：`dispatch/DRW-0057/T02/report.md`（首轮）与 `report-r2.md`（回归修复）。

已知的写集偏离（你需要判它们是否合理，而不是直接接受）：
1. `tests/test_supervisor_queue.py` 被改——**督导在 r2 明确加进写集**，因为 c3 去掉硬编码字段后该测试断言旧形状必然失效；
2. `tests/test_supervisor_wake.py:527` 被改（补"离线评审夹具"）——**不在图纸 T02 写集里**，worker 未事先申请。请判这是"必要的离线化"还是"为了让测试通过而改测试"。

请只回答四问，每问给文件与行号：

1. **c1 可复跑摘要**：`tests/test_m10_runtime.py` 的 `test_digest_reproducible` 是否真的证明"同一棵树两次收口摘要逐字相等"、且摘要里不含随机路径/输出哈希；有没有把"相等"做成恒等函数式断言（例如两次都取同一个已缓存的摘要）。
2. **c2 隔离门**：`test_test_isolation_gate` 是否覆盖"直接读、间接经模块读、子进程读"三种真实路径都拒、夹具允许；隔离门是否在**生产路径**上生效（不是只在测试里调一个断言函数）。
3. **c3 close 包**：`src/codist/supervisor_close_packet.py` 是否从已验证事实导出目标/命令/缺口；`tests/test_supervisor_queue.py:417` 的新断言是否真的能拒绝"空缺口、写死缺口、错误目标/命令"，原测试意图（`stage=close` 前的里程碑覆盖门）是否保住。
4. **c4 只诊不修**：`test_tls_diagnosed_not_fixed` 是否区分钟 `UnknownIssuer` 与其它 TLS 失败并给绕行，且证明**没有**改动信任链/验证开关/凭据。

兜底三项：
- 有没有放宽或删除既有断言、`skip`/`expectedFailure`、把生产逻辑挪进测试；
- 被改既有 `src/codist/*.py` 是否净 ≤0（自己量：`closure.py`、`closure_model.py`、`supervisor_wake.py`、`doctor.py`；新模块 ≤400）；
- 有没有越权写 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`。

输出格式（严格）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <写明是否逐条核过 AC-222/c1..c4 + 兜底三项>`

只读、不执行测试、不修改文件。
