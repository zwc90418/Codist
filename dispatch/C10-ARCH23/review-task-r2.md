# C10-ARCH23 只读评审（r2，增量）

r1 判 block 的 P1-1（已注册基线复用锚点时授权过期/撤销不复查）、P2-1（`bootstrap_check_block`
投影掩盖模块/层诊断）、P2-3（缺三处边界测试）。r2 声称已修。**只读**。

## 相对 r1 的增量

- 删除 `bootstrap_check_block` 及 `check_block` 调用；`arch_model.check_completeness` /
  `arch_layers.check_imports` 用真实 block。
- `_authorize`/`check_repository`：使用已注册锚点时，对 approval 里
  `grant.recorded#<seq>` 逐项复核事件、actor、object、expires、撤销；旧 5 条
  `operator@…` grandfather。
- 新增测试：注册后 grant 过期/撤销、只改 capability_ref、父版推进后旧候选、无投影时
  新模块/越层导入仍报错。
- 现在 rev22 `arch check` **预期退 2**（新增 `ratchet_inputs` 未登记 + `arch_ratchet` 域内
  导入 io 的越层）；rev23 草稿唯一阻断应是缺 bootstrap grant。

## 要复核

1. P1-1 是否真修：复用锚点时，基线里每个 `grant.recorded#<seq>` 是否都逐项复核
   actor/object/revision/seq/expires/revoke？过期或撤销后是否不再产生
   `W_ARCH_RATCHET_APPROVED`、且同基线再注册被拒？旧 `operator@…` 是否仍 grandfather？
2. 投影是否彻底删除（grep `bootstrap_check_block` 为空）；rev22 的 2+3 条新错误是否都是
   rev23 登记/归层后会消失的预期项，而不是被掩盖的其它错误？
3. 三处新测试是否真的覆盖：post-registration 过期/撤销、仅改 capability_ref、父版推进；
   有没有断言弱化？
4. 行数 `arch_ratchet.py` 331、`arch_register.py` 476、`ratchet_inputs.py` 34；
   80 项目标测试是否 OK；rev23 草稿 check 是否只剩缺 grant。
5. 是否还有 P0/P1 级问题（尤其：grant 的 object revision 允许 `<=` 当前 revision 是否会
   让旧授权被复用到新额度变化？`_authorize` 对 `parent_sha`/`changes` 的绑定是否仍严密？）。

只输出 P0/P1/P2 或 `REVIEW: pass`；最后一行 `REVIEW: pass` / `REVIEW: block`。
