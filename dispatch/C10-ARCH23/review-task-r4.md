# C10-ARCH23 r4 独立复审

## 0. 背景

r1/r2/r3 的 P1 都落在同一层：注册后 grant 重验与 `approval.capability_ref` 逐条 seq 绑定。督导已裁定收敛（`dispatch/C10-ARCH23/simplify-decision.md`）：

- 保留：最新已注册 ARCH 快照取锚、散文区唯一 marker、固定基线字节哈希、工作区 ratchet 字节校验、一次性 supervisor `grant.recorded`。
- 删除：`_check_approval_grants`、`_approval_refs`、ref 逐条绑定、同额度重钉的额外拒绝。
- 语义：grant 只在**新增/改变基线并注册**时核验；注册后基线是不可变事实，grant 过期/撤销不追溯；撤销只阻止未来变更。
- 不升 `codist/arch@5`，不改 ledger schema 与事件 payload。

**不要要求恢复“注册后重验”或“逐条 ref == grant seq”**。请按这套已定语义审“是否仍有绕过/误拒”，而不是按旧语义判它不够严。

## 1. 要读的文件

- `src/codist/arch_ratchet.py`（r4 从 354 行降到 309 行）
- `tests/test_arch_ratchet_anchor.py`（r4 后的锚点测试）
- `dispatch/C10-ARCH23/simplify-decision.md`
- `dispatch/C10-ARCH23/ARCH-0001.rev23.draft.md` §2.1、§9（只审这两处散文说明是否还自相矛盾）
- `dispatch/C10-ARCH23/report-r4.md`
- 可选：`src/codist/arch_register.py` 的 `_commit_registration`、`src/codist/arch_snapshot.py` 的 `rebuild`

## 2. 重点反例（逐条给结论 + 证据行号）

1. 候选同时改工作区 `arch/ratchet.json`、ARCH 草稿、marker，但不写 grant：能否注册或让 `arch check` 通过？
2. 候选新增/抬高 `lines` 或 `approval.lines`，但只伪造 `approval.capability_ref`（`grant.recorded#999` / `operator@...`），不写 grant：是否仍拒？
3. 候选写一条 grant，但对象 revision、path、目标哈希、父哈希、changes 任一不匹配：是否仍拒？
4. grant 在注册时已过期或被撤销：新基线变更是否仍拒？注册后过期/撤销：已注册基线复用是否按裁定继续通过（这是预期，不是缺陷）？
5. 固定基线文件被删、被同名重建、被改写；已注册 ARCH 快照被改；marker 缺失/重复/围栏内/路径越界/大写 hash：是否 fail-closed？
6. 回滚到历史基线：本次回滚 grant 绑定 parent/target/changes 时是否通过；历史 approval ref 是否只作审计、不再误拒？
7. 同额度重钉（字节变、changes=[]）：有匹配 grant 时通过，无 grant 时拒？
8. bootstrap：seq289 的 canonical reason（parent null、changes []、path/hash/rev 23）是否仍被严格绑定？会不会接受同 ARCH 下别的旧 grant？
9. 注册锁内父版本推进：旧 seq 的 grant 是否失效？锁内拒绝是否清空预检 warning、且不写快照/不追加事件？
10. P2：rev23 草稿 §2.1 的 `arch_ratchet` 行与 §9 是否已一致标明“rev23 起接锚”，不再同时说“未接线/已接锚”？

## 3. 边界

- 只读；不要跑测试套件（会挂死），不要改文件，不要写 Git。
- 结论落 `dispatch/C10-ARCH23/codex-r4.md`。
- 输出格式：先列 P0/P1/P2（如无写“无”），每条带文件:行号与具体反例；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
- 如果认为某条只是旧语义下的“不够严”，不要判 P1；按 `simplify-decision.md` 的已定语义判断。
