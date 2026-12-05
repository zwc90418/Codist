P0=0 / P1=3 / P2=1。

- **P1-1：重建可能覆盖并发注册结果。** [drawing.py:1725](/F:/codist/src/codist/drawing.py:1725) 从读取事件、检查差异到写回均未持写者锁。纯内存模拟“检查后另一注册完成”，结果为 `exit=0, ok=True, lock_calls=0, before=96, after=95`：新增条目被静默删除，违反 §1.2 和 R18。**必改：默认重建在同一 `Ledger.locked()` 内完成读取、核验及写回，并补并发回归测试。**

- **P1-2：重复事件的 `prd.hash` 冲突被忽略。** [drawing_registry.py:234](/F:/codist/src/codist/drawing_registry.py:234) 重复分支只比较 `drawing_hash/json_hash`，随后跳过产物核验。内存追加同版本、仅 `prd.hash` 不同且重新计算封套哈希的事件，`verify_chain` 通过，重建仍输出 `exit=0, findings=[], ok=True`。违反 §1.2 的产物 `prd.hash` 必须与事件一致。**必改：重复事件也校验 PRD 哈希及产物一致性，冲突时拒绝重建。**

- **P1-3：payload 输入错误与账本损坏无法结构化区分。** [ledger_core.py:217](/F:/codist/src/codist/ledger_core.py:217) 调用 `validate_payload('loop.started', {})` 得到普通 `LedgerError / E_SEGMENT_TAMPERED`，对应 fix 是“找回原始段并复验完整链”。`E_PAYLOAD_SCHEMA` 仅存在于文案，违反 R6 的“不从错误文案猜状态”；该取舍不可接受。**必改：增加异常子类型或结构化分类字段，可保留旧码，但必须测试消费者无需解析文案即可区分输入拒绝与链损坏。**

- **P2-1：JSON 模式遗漏纯字节漂移原因。** [drawing.py:1685](/F:/codist/src/codist/drawing.py:1685) 模拟 registry 仅多一个空格，`--check --json` 返回 `3`，但报告为 `findings=[], ok=False`；漂移码只在文本分支打印，未满足 §1.2 的逐条报告。**必改：把字节或顺序漂移加入共同 findings，再统一输出文本与 JSON。**

五项核对结论：

1. `--fail-on`：通过。真实 PRD 的默认及 strict 输出、退出码与 HEAD 逐字一致；命中退 3，未知/空码退 2，strict 组合退 2。
2. registry：不通过，见上述问题；`_commit` 写序和 `merged_registry` 未改。
3. payload：36 类齐全，175 条逐条通过，形状测试通过；所列 producer 未发现顶层契约不匹配，nullable 字段有 producer 依据。错误分类须修。
4. 锁测试：源码确实启动子进程、等待持锁、断言 Busy，并验证正常退出及 terminate 后恢复；使用临时根，有等待超时和释放重试。本轮只读限制下未运行需要创建临时账本的测试。
5. 范围：账本及指定已注册产物 diff 为空，仍为 175 条。能力基线仅新增所述四项，旧条目未改，摘要与文档投影测试通过。status 另含 `test_layers.py` 的必要夹具补键及 A7 记录文件。

本轮实跑 32 项只读测试通过；全程未写文件、账本或 Git，未重跑全量 2140 项。

**REVISE：必须修复 P1-1、P1-2、P1-3。**