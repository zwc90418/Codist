P0: 0  
P1: 4  
P2: 3  
P3: 0

## 核心争议裁定

**C-02 是 T01 的真实依赖阻塞，不是新撤销事件写错。** `src/codist/grant.py:172` 按 REQ-201 写入目标 `grant.recorded` 的十进制 seq。`drawings/DRW-0048.md:642` 要求的却是：**同一笔未结算分配**在撤销前通过、撤销后被真实 REQ-184 门拒绝。当前 `src/` 只有 `ratchet_headroom@1` 的形状登记，没有 `ratchet.allocated` 事件及其未结算分配读侧。`arch_ratchet._authorize` 审的是基线变更，不是分配。

**只改 `_active_grant` 识别 `str(seq)`，能修旧门，不能验收 C-02。** 最小正确路径是由督导另派或升版图纸：补齐 REQ-184 这条最窄生产接缝，让真实分配绑定授权 seq，由 headroom 门在使用未结算额度时复核授权；再在 T01 测试里对同一笔分配做撤销前后两次判定。生产改动必须越出 T01 三文件写集；不应让 worker 补写 `cause_seq` 来迎合旧门。

**run1 没有把 C-02 报绿。** 草稿明确称旧门为诊断探针；单项回执 `dispatch/DRW-0048/T01/run/02-expiry-allocation.out:10` 与整包回执 `dispatch/DRW-0048/T01/run/07-grant-suite.out:22` 一致。C-01…C-06 对应 c1…c6，C-07 是整包，C-08 是账本入口负例。已有回执为 T01 **7/8**、形状回归 **18/18**。四类 scope 往返、未知 kind、无 scope 旧记录、非 supervisor 拒写和 `list` 前后字节不变均有实际断言；三个可选字段已登记并深验，未见改动历史必填集。本评审只读核对，未重跑测试、未改文件、未写 Git。

## Findings

- [P1] `tests/test_m10_grant.py:123` — **C-02 的判据可能在依赖仍缺失时变绿。** 两次调用都只传基线、行数差和授权，没有分配事件；只修旧门的十进制匹配，现有测试就能通过。把这段保留为单独的旧门回归；C-02 必须从真实分配进入生产读侧，并断言因其绑定授权已撤销而拒绝。C-07 随之红，不另计。
- [P1] `src/codist/grant.py:52` — **旧授权串兼容漏了一种已有读法。** 无精确引用、无 `cause_seq` 时，只按 `payload.grant_id` 查旧 `authorization`。旧消费者也认放在 `capability_ref` 的授权串；若 `grant_id` 是旧标签、`capability_ref` 唯一命中，新的 `list` 会误报有效。C-06 只把授权串放进 `grant_id`。建议仅在旧格式分支合并两字段的候选，唯一命中才撤，并补唯一、歧义两例；十进制新格式不得回退。
- [P1] `src/codist/supervisor_queue.py:194` — **新撤销与实际授权决策不一致，不只影响棘轮探针。** `stage_grant` 忽略十进制 `grant_id`：撤销凭据与原授权不同时，目标仍可用于阶段确认；复用同一授权串时，又可能误撤其他 seq。`src/codist/supervisor_judge.py:97` 有同类判断。C-06 证明的是 `GrantCli.list` 只撤一份，不是生产决策也只撤一份。应另派写集外修复，让消费者共用精确目标解析，并以同串双授权验证“目标拒、另一份仍可用”。
- [P1] `tests/test_m10_grant.py:151` — **C-04 证明了拒写和零新增，但没有兑现 W-01 的拒绝码。** `drawings/DRW-0048.md:249` 指定 `E_FIELD_OUT_OF_RANGE`；`src/codist/grant.py:36` 实际抛 `CapabilityError`，其码是 `E_CAPABILITY`。测试只验异常类。应对齐入口与注册图纸并逐项断言 `exception.code`；若决定保留能力错误码，应先修订图纸，而非把当前绿灯当作该码的证据。
- [P2] `src/codist/grant.py:151` — **C-03 给出的修复命令缺必填 `--actor-id`。** 即使填完提示中的占位符，CLI 仍会在参数解析阶段拒绝。`tests/test_m10_grant.py:142` 只查子串，随后绕过 CLI 用 helper 撤销。补全提示，并验证按提示经 CLI 撤销后冲突消失。
- [P2] `tests/test_m10_grant.py:110` — **目标筛选没有独立反例。** 测试查询目标时，另一条记录已经过期；即使完全忽略 `object_id` 和 `revision`，断言仍会通过。应放入同 kind、同为 active、但对象或版本不同的干扰记录，分别验证筛选。
- [P2] `dispatch/DRW-0048/T01/draft.md:39` — **写集回执能证明三条路径的状态，不能证明没有写过其他路径。** `dispatch/DRW-0048/T01/run/11-write-set.out:3` 与声明的两新增、一修改相符，但命令本身按这三条路径过滤。这不是发现越界；建议将结论限于回执能证明的范围，若要证明排他性，下轮留开工前后全工作区差量并区分既有脏项。

## 结论

**fail**。支持 `propose(repair)`：保留 C-02/C-07 的红态，先安排 REQ-184 生产接缝，再接回验收。即使旧棘轮探针单独转绿，也不能据此关闭 T01。