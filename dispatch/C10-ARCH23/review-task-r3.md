# C10-ARCH23 只读评审（r3，代码 P1/P2 + ARCH rev23 草稿）

仓库根 `F:\codist`。r2 判 block 的 1 P1 + 2 P2 已由 r3 修；bootstrap grant 已由督导写入
（账本 seq289，reason 绑定 `arch/ratchet-baselines/ARCH-0001.rev23.json`，sha256=c1fc5ccf…）；
rev23 草稿 `arch check` 已退 0（4 条既有 `W_ARCH_RATCHET_APPROVED` + 1 budget）。
**只读**：不改文件、不跑全量、不写 Git。

## 要复核（代码）

1. **P1**：`_authorize` 是否对 child 中每个 `grant.recorded#<seq>` 逐条要求等于本次授权事件，
   bootstrap 与 growth 一致？旧 `operator@…` 是否仍 grandfather？注册后 `_check_approval_grants`
   是否不再接受“无关但未过期”的旧 grant（要能证明引入该额度的那次授权）？
2. **P2**：锁内拒绝时回执是否不再保留预检 `W_ARCH_RATCHET_APPROVED`？
3. **P2**：合法回滚恢复历史 `operator@…` / 历史 `grant.recorded#` 时是否放行，同时仍核本次
   grant 的 parent/new/changes？正向 growth 是否仍逐条绑定？
4. 84 项目标测试 + 12 项回滚测试是否真绿；行数 arch_ratchet 354、register 476。

## 要复核（ARCH rev23 草稿，文件 `dispatch/C10-ARCH23/ARCH-0001.rev23.draft.md`）

1. 机器块相对 rev22：只应新增 `ratchet_inputs`（spec-arch/io/existing）、`arch_ratchet`
   domain→service、`revision` 23、`confirmation`；其余 components/layers/planned/ADR/PRD pin 不变。
2. 散文区有且只有一条 marker：
   `<!-- codist-ratchet-baseline@1 path=arch/ratchet-baselines/ARCH-0001.rev23.json sha256=c1fc5ccf… -->`
   且路径/hash 与固定基线文件一致；marker 在围栏外、唯一。
3. §2.1 107 行与机器块 existing 一一对应（组件/层一致）；§2 组件计数 107/8；
   §9 增加 rev23 接锚说明；rev23 changelog 不声称改 PRD/需求/层图之外的事。
4. `arch check` 草稿退 0、无模块/层错误；`arch register` 成功后 `arch rebuild --dry-run`
   应能只凭 verified events + 快照 + marker 重建。
5. grant seq289 的 object/reason/expires/authorization 与 marker/baseline 完全一致；
   bootstrap 的 4 条 warning 与 rev22 逐字相同。

## 结论

只输出 P0/P1/P2 或 `REVIEW: pass`；最后一行必须是 `REVIEW: pass` 或 `REVIEW: block`。
