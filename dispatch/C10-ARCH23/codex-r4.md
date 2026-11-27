# C10-ARCH23 r4 astra 复审

> 只读复审；按 `dispatch/C10-ARCH23/simplify-decision.md` 的一次性授权语义审查。

P0：无。  
P1：无。  
P2：无（限本次指定范围）。

按 `simplify-decision.md` 的一次性授权语义，逐项结论如下。此次仅静态审查代码、测试与已有收据，未运行测试套件。

1. **同时改工作区、草稿和 marker，无匹配 grant：拒绝。** 父锚取自最新已注册快照；目标 marker 改变后必须经过 `_authorize`，工作区字节还须匹配目标哈希。证据：[arch_ratchet.py:178](/F:/codist/src/codist/arch_ratchet.py:178)、[arch_ratchet.py:219](/F:/codist/src/codist/arch_ratchet.py:219)；对应反例：[test_arch_ratchet_anchor.py:165](/F:/codist/tests/test_arch_ratchet_anchor.py:165)。

2. **伪造 `approval.capability_ref` 不能授权新增或抬高额度。** ref 仅作审计；实际授权依赖 grant 的对象、顺序、完整 canonical reason 和有效状态。证据：[arch_ratchet.py:161](/F:/codist/src/codist/arch_ratchet.py:161)。`grant.recorded#999` 无 grant 被拒的断言见 [test_arch_ratchet_anchor.py:152](/F:/codist/tests/test_arch_ratchet_anchor.py:152)；`operator@...` 没有放行分支。

3. **revision、path、目标哈希、父哈希、changes 任一不匹配：拒绝。** revision 精确比较，其他字段纳入 canonical reason 整串比较；错误、重复 changes 或非 canonical 编码也不匹配。证据：[arch_ratchet.py:156](/F:/codist/src/codist/arch_ratchet.py:156)、[test_arch_ratchet_anchor.py:193](/F:/codist/tests/test_arch_ratchet_anchor.py:193)。

4. **注册时已过期或撤销：新变更拒绝；注册后过期或撤销：已注册基线复用继续通过，符合裁定。** 生命周期检查只在授权新变更时调用；同 revision 重放、同 marker 复用提前返回。证据：[arch_ratchet.py:142](/F:/codist/src/codist/arch_ratchet.py:142)、[arch_ratchet.py:193](/F:/codist/src/codist/arch_ratchet.py:193)、[test_arch_ratchet_anchor.py:321](/F:/codist/tests/test_arch_ratchet_anchor.py:321)。

5. **缺档、异字节同名重建、改写、快照篡改及所列非法 marker：均拒绝。** 固定基线核验字节哈希，ARCH 快照同时核验完整正文哈希与机器块；marker 检查唯一性、围栏、固定路径及小写哈希。证据：[arch_ratchet.py:33](/F:/codist/src/codist/arch_ratchet.py:33)、[arch_ratchet.py:64](/F:/codist/src/codist/arch_ratchet.py:64)、[arch_ratchet.py:111](/F:/codist/src/codist/arch_ratchet.py:111)。重建遍历历史引用核验：[arch_ratchet.py:292](/F:/codist/src/codist/arch_ratchet.py:292)。**删除后恢复完全相同字节会通过**；这是恢复同一内容事实，哈希机制不追踪删除历史。

6. **合法历史回滚通过，历史 approval ref 不再误拒。** 历史 marker 必须与已注册快照一致，随后仍按本次 parent/target/changes 授权。证据：[arch_ratchet.py:212](/F:/codist/src/codist/arch_ratchet.py:212)；历史 operator/grant 两种 ref 及错误绑定反例见 [test_arch_ratchet_anchor.py:420](/F:/codist/tests/test_arch_ratchet_anchor.py:420)。

7. **同额度重钉：匹配 grant 通过，无 grant 拒绝。** 字节变化仍进入授权；`changes=[]` 没有额外拒绝条件。证据：[arch_ratchet.py:164](/F:/codist/src/codist/arch_ratchet.py:164)、[test_arch_ratchet_anchor.py:239](/F:/codist/tests/test_arch_ratchet_anchor.py:239)。

8. **bootstrap 严格绑定，不接受仅“同 ARCH”的旧 grant。** parent 无锚时生成 `parent_sha256=null`、`changes=[]`，仍精确绑定目标 path/hash、revision，并要求 grant seq 晚于父注册。实际 [ledger/current.jsonl:289](/F:/codist/ledger/current.jsonl:289) 与上述合同一致，晚于父注册 seq288；固定基线与工作区的实测哈希均匹配 marker。证据：[arch_ratchet.py:164](/F:/codist/src/codist/arch_ratchet.py:164)。实现不硬编码 seq289；另一条满足全部相同约束的有效授权可接受，符合裁定。

9. **锁内父版本推进会使旧 seq grant 失效；该拒绝清空 warning，且不产生注册副作用。** 锁内重新读取 verified events，再检查棘轮；拒绝发生在写快照和追加注册事件之前。证据：[arch_register.py:397](/F:/codist/src/codist/arch_register.py:397)、[arch_register.py:407](/F:/codist/src/codist/arch_register.py:407)、[arch_register.py:428](/F:/codist/src/codist/arch_register.py:428)。对应父推进与过期断言：[test_arch_ratchet_anchor.py:466](/F:/codist/tests/test_arch_ratchet_anchor.py:466)、[test_arch_ratchet_anchor.py:392](/F:/codist/tests/test_arch_ratchet_anchor.py:392)。

10. **指定两处散文已一致。** §2.1 的 `arch_ratchet` 行明确“rev23 起接锚”；§9 将旧“未接线”限定于 rev22 及以前，并说明 rev23 接锚及授权不追溯。证据：[草稿:327](/F:/codist/dispatch/C10-ARCH23/ARCH-0001.rev23.draft.md:327)、[草稿:628](/F:/codist/dispatch/C10-ARCH23/ARCH-0001.rev23.draft.md:628)。

当前环境为只读且禁止提权，无法写入 `dispatch/C10-ARCH23/codex-r4.md`；以上为完整复审正文，需由可写会话落盘。

REVIEW: pass