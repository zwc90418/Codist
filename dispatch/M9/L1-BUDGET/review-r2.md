**VERDICT**: `NEEDS_FIX`  
**COUNTS**: `P0=0, P1=0, P2=3, Note=1`（代码、测试与写集口径；C-04 验收阻断另列）

**FINDINGS**
- [P2] **P2-2，完整 `deferred` 列表未严格比对。** `src/codist/worker.py:229` 使用 Python 的 `==`；L2 中的 `revision: 1` 在 L1 被改成 `true` 或 `1.0`，两个列表仍会判等。另在 `src/codist/worker.py:228`，L2 条目缺少 `task_id` 会先抛 `KeyError`，而非约定的 `BLOCK_WORKER_CONTEXT`。按 R5/R15，先校验条目形状，再比较规范 JSON 字节；为这两种输入补负例。
- [P2] **P2-2，快照漂移可能报错码不对。** `src/codist/worker.py:221` 在尾哈希复核前调用 `_context`。若初读事实指向 T01、构建 L1 前督导已切换到 T02，`src/codist/worker_prompt.py:81` 会先报 `BLOCK_ROUTE_MISMATCH`，到不了漂移检查。不会误派工，但把并发变化报成了路由错误。按 R6/R18，应保留初始路由校验和 1024 字节硬门，把依赖 L1 的 `_context` 校验移到尾哈希复核后，并补此时序用例。
- [P2] **P2-3，16 项单测已修，C-01 探针未同步。** `tests/test_worker_contract.py:4565` 确实解析了实际提示词；但 `dispatch/M9/L1-BUDGET/run/c01_probe.py:111` 解析的是另读的 `l1_raw`，对 `prepared.prompt` 只搜索禁写路径子串。即使提示词漏掉 pin 的 revision/hash，探针仍可报绿。按 R15/R22，保留已修好的 PRD 快照校验，让探针也逐字段比对实际 `L1:`、`Authority:`，再重出 C-01。
- [Note] **P1-2 仍阻断合同验收，不计作本轮代码 P1。** `dispatch/M9/L1-BUDGET/run/c04.out:10` 显示 12/13 门通过，`10-plan` 因 `E_PROGRESS_STALE` 退出 2；`dispatch/M9/L1-BUDGET/prompt.md:5` 已记载开工前 T01 受理、T02 激活。应由获授权方重生成进度文档再跑 C-04，不要求 worker 越权；C-05 不在本次复审范围。

**已关闭**：P1-1（`src/codist/ledger_view.py:361` 保留每个待恢复任务身份并绑定 L2 哈希）；P2-1（`src/codist/worker.py:186` 严格校验 `forbidden`）；P2-4（`worker_prompt.py` 对 HEAD 为零差异，两份生产文件分别为 397、396 行）。未发现新增句柄泄漏或分层依赖。现有收据记录 C-01 共 16 项、最大 1017 字节；C-02 的 T02 为 658 字节、19 条禁写路径齐全；C-03 为 196 测试通过、跳过 1 项。本轮只读，未修改文件或运行完整套件。