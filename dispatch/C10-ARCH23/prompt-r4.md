# C10-ARCH23 r4：按“阻塞风险最低”收敛 ratchet 授权层

## 0. 背景与裁定

Astra r3 仍判 block（`dispatch/C10-ARCH23/codex-r3.md`），但 r1/r2/r3 的 P1 全部落在同一层：`_check_approval_grants` 的注册后 grant 重验，以及 `approval.capability_ref` 的逐条 seq 绑定。

督导已复核并裁定（`dispatch/C10-ARCH23/simplify-decision.md`）：

- 保留：ARCH 唯一 marker + 固定基线快照 + 从最新**已注册** ARCH 快照取锚 + 基线字节哈希 + 一次性 supervisor `grant.recorded`。
- 删除：`_check_approval_grants`、`_approval_refs`、ref 逐条绑定、`字节变化必须有额度变化`的额外拒绝。
- 语义：grant 只在**新增/改变基线并注册**时核验；注册后基线是不可变事实，grant 过期/撤销不追溯。撤销只阻止未来变更。
- 不升 `codist/arch@5`，不改 ledger schema，不改 `arch.registered` / `grant.recorded` 的 payload 形状。

**不要再加回“注册后重验”或“逐条 ref == grant seq”**。如果认为收敛后有绕过，先在 `report-r4.md` 写清具体反例与最小修法，不要自行恢复旧层。

## 1. 必改代码（只动 `src/codist/arch_ratchet.py`）

先读当前文件。目标结构：

1. 删除 `_approval_refs`。
2. 删除 `_check_approval_grants`。
3. `_authorize`：
   - 签名改为 `(events, revision, marker, parent_event, parent_sha, parent, child, now)`（去掉 `rollback`）。
   - 仍用 `_changes(parent, child)` 生成 canonical changes。
   - 删除 `if parent_sha is not None and parent_sha != marker["sha256"] and not changes: raise ...`（同额度重钉允许）。
   - 删除 `approvals` 与 `all(ref == f"{GRANT_RECORDED}#{event['seq']}" ...)` 条件。
   - 仍要求：`grant.recorded`、对象 `{"kind":"arch","id":ARCH_ID,"revision":revision}`、`seq > parent_event.seq`、`payload.reason == _reason(...)`、`_active_grant(...)`。
   - 找不到时仍抛 `E_ARCH_RATCHET_GROWTH`，路径 `/ratchet/grant`。
4. `_select_baseline`：
   - `reuse_parent()` 只返回 `(parent, parent_marker)`，不再调用 `_check_approval_grants`。
   - `existing` 分支保留快照 hash 校验与历史 marker/固定基线校验，但删除 `_check_approval_grants` 调用。
   - 新 marker 分支 `_authorize(...)` 调用去掉 `rollback=` 参数。
   - 历史回滚分支只做 `_fixed_baseline` 校验，不再调用 `_check_approval_grants`。
   - 保留 `historical` 判定：`rollback=True` 且 marker 指向某个已注册旧 revision 的同一 marker 时允许。
5. 保留 `_active_grant`（注册时检查 actor/object/expiry/revocation）、`_reason`、`_changes`、`_fixed_baseline`、`_registered_marker`、`load_registered_anchor`、`check_repository`、`check_registration`、`rebuild`。
6. 检查 `from pathlib import Path` 是否仍被使用；不要留未使用 import。

不要动 `arch_register.py`、`arch_snapshot.py`、`ratchet_inputs.py` 的公开行为；如果行数因此变化，保持 `arch_register.py` 不变。

## 2. 必改测试（`tests/test_arch_ratchet_anchor.py`）

先读全文件。按新语义调整，保留锚点/篡改/并发/幂等测试：

1. 删除：
   - `test_bootstrap_rejects_approval_referencing_another_active_grant`
   - `test_reuse_rejects_historical_grant_bound_to_different_baseline`
2. `test_growth_grant_rejects_wrong_identity_hash_expiry_and_changes`：
   - 删除 `forged-ref`、`other-baseline-ref` 两个 case 及其 `row`/`overrides` 分支（ref 不再是授权事实）。
   - 其余 case 保留并继续拒。
3. 新增/替换 `test_registered_approval_grant_lifecycle`（可改名 `test_registered_baseline_survives_grant_expiry_and_revocation`）：
   - bootstrap 基线含 `{SOURCE: allowance(401, 402, reference)}`，源码 402；
   - 注册 rev24 同 marker，确认 `findings == []` 且有 1 条 `W_ARCH_RATCHET_APPROVED`；
   - 分别构造 expiry、`grant_id`、`capability_ref`、`cause_seq` 四种结束方式；
   - 之后对 rev23（重放）、rev24（重放）、rev25（新注册同 marker）都断言 `check_report` findings 为空、warning 仍为那 1 条；rev25 注册成功。
   - 关键：**注册后**过期/撤销不再拒；不要断言 `E_ARCH_RATCHET_GROWTH`。
4. 新增 `test_capability_ref_is_not_an_authorization`：
   - bootstrap 空基线；rev24 新基线 `{SOURCE: allowance(401)}`，row 的 `approval.capability_ref` 写 `grant.recorded#999`（或 `operator@...`），**不写 grant** → `assert_refused(..., "E_ARCH_RATCHET_GROWTH")`。
   - 再补一条：写入正确 grant 后，即使 ref 是伪造/无关字符串，也能注册（证明 ref 不是授权事实）。
5. 改写 `test_registration_discards_warning_after_grant_revoked_between_checks`：
   - 场景改成**新基线变更**（不是复用同 marker）：bootstrap 空基线；rev24 child `{SOURCE: allowance(401)}`，源码 401；先 grant 24；
   - preflight 后、锁前撤销该 grant；
   - 注册必须拒 `E_ARCH_RATCHET_GROWTH`，`result["warnings"] == []`，账本无 `arch.registered`，无 rev24 快照。
   - 原来的“复用同 marker + 撤销”现在应成功，不要保留旧断言。
6. `test_rollback_requires_current_grant_and_preserves_historical_approval`：
   - 保留 parent/target/changes 三个 invalid 子例；
   - `operator` 与 `grant` 两个 ref_kind 都应通过（不再要求历史 ref 等于本次 seq）；
   - 保留 followup 同 marker 的 warning 一致断言。
7. 其余测试按新语义微调；如果某条断言的是“注册后过期/撤销必须拒”，改成“注册后仍通过”，不要保留旧语义。
8. 测试总条数可增减，但必须覆盖 `simplify-decision.md` §4 的 10 个场景。

## 3. 必改 rev23 草稿（只改 `dispatch/C10-ARCH23/ARCH-0001.rev23.draft.md`）

修 r3 P2 的两处自相矛盾：

1. §2.1 第 327 行附近，`arch_ratchet` 行的说明从“检查器未接线（§12 G-2）”改为“rev23 起接锚；只从已注册快照取锚”。
2. §9 第 628-634 行附近：
   - 把“当前 `arch check` 未接线（§12 G-2），所以本表仍是人工可复核数据”改成“rev22 及以前 `arch check` 未接线（§12 G-2）；rev23 起按下条接锚”。
   - 下方 rev23 更新段保留，但把“伪造/过期/错对象授权”改成“注册时伪造/过期/错对象授权”，并补一句“注册后的 grant 过期/撤销不追溯已登记基线；撤销只阻止未来变更”。
3. 不要改机器块、不要改 revision、不要改 marker、不要改 §2.1 行数/编号。

## 4. 验证（worker 只跑定向，不跑全量）

```text
{python} -m unittest tests.test_arch_ratchet_anchor tests.test_arch_review tests.test_arch_register tests.test_arch_snapshot tests.test_arch_v4_gates tests.test_arch_schema_versions tests.test_arch_progression -v
{python} -m codist.arch check dispatch/C10-ARCH23/ARCH-0001.rev23.draft.md
```

预期：

- 定向测试 OK；
- 草稿 `arch check` 退出 0，仍为 4 条 `W_ARCH_RATCHET_APPROVED` + 1 条 `W_ARCH_BUDGET_UNCALIBRATED`；
- `arch_ratchet.py` 行数下降且 <400；`arch_register.py` 行数不变。

证据落 `dispatch/C10-ARCH23/run/20-r4-*.out` 起，不要覆盖旧证据。

## 5. 边界

- 不写 Git；不注册 rev23；不追加/修改真实 `ledger/current.jsonl`；不改 `arch/ARCH-0001.md`、`arch/ARCH-0001.rev23.md`、`arch/REGISTRY.json`、`arch/ratchet.json`、`arch/ratchet-baselines/`。
- 不碰 `dispatch/DRW-0019/**`。
- 测试必须用临时根；不得把真实仓库当夹具。
- 遇到无法在不恢复旧授权层的前提下解决的问题，写 `dispatch/C10-ARCH23/blocked.md`，说明具体反例/规则/最小修法，不要自行扩大改动。

## 6. 回执

写 `dispatch/C10-ARCH23/report-r4.md`：

- 结论先行；
- 代码 diff 统计（文件、行数增删）；
- 删除/保留的判定点清单；
- 每条测试覆盖的场景；
- 定向测试与 `arch check` 的命令、退出码、warning 数；
- 仍未覆盖的风险（如有）；
- 明确“未写 Git、未动真实 ARCH/ledger”。
