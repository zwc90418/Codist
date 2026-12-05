# C10-ARCH23 r3：修 r2 的 1 条 P1 + 2 条 P2

## 0. 背景

astra r2 判 block（`dispatch/C10-ARCH23/codex-r2.md`）：

- **P1**：首次建锚（bootstrap）时 `_authorize` 跳过逐条 approval 绑定；`_check_approval_grants`
  接受同一 ARCH 下任意仍有效且 `revision <= source_revision` 的旧 grant，没有核对该 grant
  是否授权了这条额度。注册后撤销真正的 bootstrap grant、但引用一个更早的有效 grant，
  仍可得到 `W_ARCH_RATCHET_APPROVED`。
- **P2**：锁内复核拒绝注册时，返回的 `report` 仍保留预检的 `warnings`，同一回执可能同时有
  `E_ARCH_RATCHET_GROWTH` 和该路径的 `W_ARCH_RATCHET_APPROVED`。
- **P2**：合法回滚恢复历史 approval 时，`_authorize` 要求历史 ref 等于本次回滚 grant 的新
  seq；历史基线保留旧 ref，会被误拒。回滚应分别核验“本次变更授权”和“历史审批引用”。

## 1. 必改

1. **P1 首次/变更绑定额度**：`_authorize` 无论 `parent_sha` 是否为 None，都要计算 child 中
   所有 `approval.capability_ref`：
   - 以 `grant.recorded#` 开头的 ref：必须**逐条等于**本次授权事件的 `grant.recorded#<seq>`
     （bootstrap 与 growth 都一样）；否则拒。
   - 旧 `operator@...` ref：grandfather，不要求等于本次 grant（这是既有 5 条的兼容口）。
   同时，`_check_approval_grants` 在使用锚点复用时，只接受：
   - `operator@...`：兼容；
   - `grant.recorded#<seq>`：该事件必须就是**引入该额度的那次基线变更**的授权。若无法从
     历史基线确认“引入者”，至少要求该 grant 的 `reason` 与基线文件引入时的 canonical
     reason 一致（可用 marker 指向的 baseline 文件中该 path 的 approval 与事件 reason 比对），
     或明确在 `_fixed_baseline` 记录每个 ref 的来源 revision。不要只看 `revision <=`。
2. **P2 锁内拒绝清空预检 warnings**：`_commit_registration` 在 `arch_ratchet.check_registration`
   返回 blocking 时，返回 `{**report, "findings": ratchet, "warnings": []}`（或把 warnings
   替换为锁内结果），不得同时保留旧 warning。
3. **P2 回滚**：`_authorize(..., rollback=True)` 时，`approvals` 的逐条 `== 本次 grant seq`
   要求跳过；改为分别校验：本次 grant 绑定 parent/new/changes；历史 approval 按
   `_check_approval_grants` 的兼容口径（operator 或历史 grant）核验。正向 growth 仍保持
   逐条绑定。
4. 新增测试：
   - bootstrap 基线中某条 approval 引用**别的**有效 grant（非本次 bootstrap）→ 拒；
   - 锁内拒绝时回执不含该路径的 `W_ARCH_RATCHET_APPROVED`；
   - 合法回滚恢复历史 `operator@...` 与历史 `grant.recorded#` approval → 通过；
   - 回滚时本次 grant 不对 parent/new hash 仍拒。

## 2. 验证

- `{python} -m unittest tests.test_arch_ratchet_anchor tests.test_arch_review tests.test_arch_register tests.test_arch_snapshot tests.test_arch_v4_gates tests.test_arch_schema_versions tests.test_arch_progression -v` → OK；
- `{python} -m codist.arch check dispatch/C10-ARCH23/ARCH-0001.rev23.draft.md` → 仍只缺
  bootstrap grant（`E_ARCH_RATCHET_GROWTH` + budget warn），无模块/层错误；
- 行数 `arch_ratchet.py` <400、`arch_register.py` ≤493；证据落
  `dispatch/C10-ARCH23/run/16-r3-*.out` 起；更新 report（`report-r2.md` 追加 r3）。

## 3. 边界

不写 Git；不碰真实 ARCH/ledger/docs；bootstrap/rev23 由督导做。自评审预期失败，写 `blocked.md`。
