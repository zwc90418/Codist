# C10-ARCH23 只读评审（r1）

仓库根 `F:\codist`。评审 `D-C8-RATCHET-BASELINE` 的实现：基线锚 + 固定快照 +
`grant.recorded` 授权。设计依据 `dispatch/C10-ARCH23/astra-plan.md`（271 行）。
**只读**：不改文件、不跑全量、不写 Git。

## 改动范围

- `src/codist/arch_ratchet.py`（320 行）：`parse_marker`、`load_registered_anchor`、
  `_select_baseline`、`_authorize`、`check_repository`、`check_registration`、`rebuild`、
  `bootstrap_check_block`。
- `src/codist/arch_register.py`（477 行）：`check_block` 接线；`register_file` 在账本锁内
  走 `_commit_registration`；`rebuild_file` 改走 `arch_ratchet.rebuild`。
- `src/codist/arch_snapshot.py`：`rebuild(..., additional_orphans=...)`。
- 新增 `src/codist/ratchet_inputs.py`（34 行，spec-arch/io）。
- 新增 `tests/test_arch_ratchet_anchor.py`（305 行，8 项）。
- 真实 bootstrap/rev23 尚未做；当前 `arch/ARCH-0001.md` 仍是 rev22、无 marker。

收据在 `dispatch/C10-ARCH23/run/`；报告 `report-r1.md`。

## 要挑的问题（逐条给结论 + 证据）

1. **`bootstrap_check_block` 的临时模块投影**：`arch_register.check_block` 对“已注册 rev22”
   把 `arch_ratchet` 投影为 service、并临时加入 `ratchet_inputs`，以便 `arch check` 在 rev23
   注册前仍退 0。这是否是掩盖 `E_ARCH_MODULE_UNMAPPED`/`E_ARCH_LAYER_IMPORT_INPUT` 的
   诊断绕过？是否应该删掉、接受 rev22 在过渡期红？给 P 级与建议。
2. **锚的真实性**：`_select_baseline`/`_latest_anchor` 是否只信已验证账本中的最新已注册
   ARCH 快照（不是工作区草稿）？`parse_marker` 对缺失/重复/围栏内/越界/坏 hash 是否 fail-closed？
3. **授权**：`_authorize` 的 canonical `reason` 是否绑定 `{kind,format,path,parent_sha256,sha256,changes}`；
   `changes` 是否由父/子基线的**有效额度**（lines 与 approval.lines 取大）算出，且排序/无重复？
   `grant.recorded` 的 object/revision/actor/seq/expires/撤销检查是否完整？
   伪造 `capability_ref`（只改字符串）能否放行？旧 5 条 approval 是否被 bootstrap 正确 grandfather？
4. **同改动抬 lines**：同时改 `arch/ratchet.json`、`arch/ARCH-0001.md` 草稿与 marker、
   但不追加 grant（或 grant 的 parent/new hash 不对）时，`arch check` 与 `arch register` 是否都拒？
   父版在读取后推进（并发）时是否重新取事件并拒？
5. **注册语义**：`_commit_registration` 把 `same_revision` 的 `existing` 改成 `next(iter(...))`，
   是否仍能区分“同 revision 同 hash 幂等”与“同 revision 不同 hash 拒绝”？
   注册失败是否保证不写 ARCH 快照、不追加事件？账本锁是否覆盖父版复核与 append？
6. **rev23 可注册性**：新增 `ratchet_inputs`（io）并改 `arch_ratchet` domain→service 是否
   合法触发 `REQ-94` 评审范围？`arch check` 在 rev23 草稿（含 marker、模块、层变化）上
   能否通过（grant 先不入账时应因缺 grant 拒，这是预期）？
7. **测试强度**：8 项新测试是否覆盖 §6 表（无 grant、伪造/过期/错对象/错 hash、删档重建、
   工作区双改、bootstrap 保留 4 条 warning、合法 growth、同版重放、并发、marker 缺失/重复/
   围栏/越界）？有没有断言被弱化（例如只断言非空 findings）？
8. **行数/回归**：`arch_ratchet.py` 320（<400）、`arch_register.py` 477（≤493）、
   `arch_snapshot.py` 318；`arch check` rev22 现在是否仍退 0 且 4 条 warning 逐字不变；
   既有 107 项定向测试是否真绿。
9. **可回滚性**：注册失败留下孤儿 baseline 快照是否只报告不删除；rev23 回滚是否只能新增 rev24
   + `rollback_of`，不能删历史 marker。

## 结论

只输出 P0/P1/P2 或 `REVIEW: pass`；最后一行必须是 `REVIEW: pass` 或 `REVIEW: block`。
