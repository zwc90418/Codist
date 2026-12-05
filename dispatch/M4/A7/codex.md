四项均 **CLOSED**，本轮范围内未发现新增问题。

- **P1-1 — CLOSED**：[drawing.py:1666](/F:/codist/src/codist/drawing.py:1666) 将读事件、核产物、比对和写回置于同一写者锁内。内存探针确认执行顺序；异常退出先释放上下文，再进入错误处理。[ledger_store.py:406](/F:/codist/src/codist/ledger_store.py:406) 用 `finally` 解锁。`--check` 不取锁、不写回；Busy 返回 4。
- **P1-2 — CLOSED**：[drawing_registry.py:241](/F:/codist/src/codist/drawing_registry.py:241) 同时比较 `drawing_hash/json_hash/prd_hash`。分别注入三种冲突均返回 3、禁止写回；相同重复事件保留首条时间，首条产物仍经过字节及字段核验。
- **P1-3 — CLOSED**：[ledger_core.py:220](/F:/codist/src/codist/ledger_core.py:220) 将形状及深校验拒绝统一为 `PayloadSchemaError`；[ledger_store.py:152](/F:/codist/src/codist/ledger_store.py:152) 将读链拒绝包装为普通 `LedgerError`。已验证坏 payload 输入与重算封套哈希后的坏链可按类型区分；CLI 退出码及首行格式保持原样。
- **P2-1 — CLOSED**：[drawing.py:1678](/F:/codist/src/codist/drawing.py:1678) 将纯字节漂移加入共同 findings。内存注入尾部空格后，文本与 JSON 均报告 `E_REGISTRY_DRIFT`，退出 3。

验证：15 项现有只读测试及 9 项内存核验通过；真实 registry 检查为 0／95 条，账本校验为 0／175 条，PRD 默认为 0、指定 `--fail-on` 为 3；registry Git diff 为空。

遵守只读约束，未实跑写盘夹具、真实持锁子进程或默认重建写回；对应测试源码已核对，全量日志记录为 **2147 tests / OK**，不作为本轮重跑结果。

新发现：**P0=0 / P1=0 / P2=0**；无新增必改项。

ACCEPT