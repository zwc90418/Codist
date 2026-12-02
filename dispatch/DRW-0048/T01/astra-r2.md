P0: 0  
P1: 4  
P2: 1  
P3: 1

## 三件事裁定

1. **C-02 真绿，限于 rev2 定义的只读接缝。** `tests/test_m10_grant.py:139` 用真实账本记录 `ARCH-0001` 的 headroom 授权；`:142` 和 `:151` 把**同一个 `allocation`、同一个 `NOW`** 传给生产函数。中间的 `_revoke` 调用 `GrantCli.revoke`，追加真实 `grant.revoked`，随后重新读取已验证事件。前后差异不是到期造成的，也不是比较 `list` 文案。W-10 还验证旧门撤销前放行、撤销后抛 `E_ARCH_RATCHET_GROWTH`，另一授权仍有效（`tests/test_m10_grant.py:165`）。
2. **未越过写侧边界，也未造分配事实。** `src/codist/arch_ratchet.py:163` 只读传入的事件和分配；未见新增 `ratchet.allocated`、改动 `ledger_core` 事件类型或修改历史基线、棘轮快照。旧引用用例只向临时账本追加夹具，生产撤销仍只写十进制 seq。完整 REQ-184 写侧和 `supervisor_queue` / `supervisor_judge` 消费修复均未交付，草稿对此说明准确；四路径收据本身不是全仓排他性证明。
3. **`_active_grant` 过宽，构成 P1；受影响的是新读侧，不是旧 `_authorize` 可被任意对象绕过。** `_authorize` 在 `src/codist/arch_ratchet.py:193` 仍独立钉住 `arch / ARCH-0001 / revision`。`allocation_valid` 没有这层前置条件，因而把“封套和 payload 自洽”误当成“对象获准用于棘轮”。最小修法是恢复固定对象约束，保留十进制撤销识别，不动 `_authorize`。

## Findings

- [P1] `src/codist/arch_ratchet.py:155` — **非架构对象的授权能通过分配门。** 这不是推测：`tests/test_m10_grant.py:180` 沿用 `_record` 默认的 `prd / PRD-0001`，`:182` 明确断言它有效，把错误行为锁成了绿灯。恢复固定 `arch / ARCH_ID` 校验；把旧引用兼容用例改绑合法 ARCH，再补 PRD 对象和其他 ARCH id 均返回 `False` 的反例。
- [P1] `src/codist/arch_ratchet.py:156` — **同一 `now` 下，分配门和授权列表能给出相反结果。** `Ledger.verified_events()` 返回全量事件；新读侧只比较 `expires_at`，不比较授权或撤销的 `at`。因此未来才记录的授权能提前放行，未来才发生的撤销也能提前拒绝。`grant.py:82` 的列表投影会排除这两类未来事件。应在新接缝按 `at <= now` 取可见事件，并分别覆盖授权时刻、撤销时刻的前一刻和等值边界。
- [P1] `src/codist/arch_ratchet.py:148` — **旧撤销在两个生产读侧没有唯一解释。** 若旧事件的 `grant_id` 指 `grant.recorded#A`、`cause_seq` 指 B，逐笔 `or` 会让 A、B 同时失效；`grant.py:50` 的列表投影只取 A。反过来，仅由旧授权串唯一命中的撤销，列表认、分配门不认。应让新分配读侧复用同一套单目标解析：十进制只认自身，旧引用最多确定一笔，歧义不得撤多份。补相互冲突的精确引用及仅授权串唯一命中两例。
- [P1] `src/codist/grant.py:95` — **旧歧义的 fix 可执行，但不能解除 `list` 的失败状态。** 每次重放都会把同一旧事件重新加入 `ambiguous`；即使按提示精确撤销、甚至所有候选都已撤销，`:166` 仍把它列为冲突，CLI 仍退出 1。`tests/test_m10_grant.py:264` 修复后只看授权行，不看冲突和退出码。应区分不可变的历史歧义与仍待处理的冲突，并补“无待处理候选时 `list` 退出 0”的断言。
- [P2] `drawings/DRW-0048.md:391` — **W-10 的机器错误码与证据不一致。** 新门按合同返回 `False`，旧门实断言 `E_ARCH_RATCHET_GROWTH`；两者均未证明机器块登记的 `E_FIELD_OUT_OF_RANGE`。行为负例成立，错误码证据不成立。应由图纸属主对齐登记，不应让 worker 改旧门抛码来迁就图纸。
- [P3] `dispatch/DRW-0048/T01/draft.md:15` — “下方路径限定的 `git status` 仅证明三条指定路径”应改为“四条”；保留“不作为全工作区排他性证据”的限定。

## 结论

**fail**。C-01…C-06 对应 AC-227/c1…c6，C-07 是整包，C-08 是账本入口负例。现有 10/10、18/18、19/19 回执与督导实测一致；C-02 本身不判假绿，但不能覆盖上述授权判定缺陷。此次仅作只读评审，未重跑测试、未改文件、未写 Git。