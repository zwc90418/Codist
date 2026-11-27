# C10-ARCH23：Astra 升版建议的过度工程复核与收敛裁定

日期：2026-11-20
角色：supervisor（操作员已授权：除需求变更/大架构调整外可签字与裁定）
范围：只裁 ③ `D-C8-RATCHET-BASELINE` 的 ARCH rev23 方案，不动 ④⑤①②，不碰 M7。

## 1. 结论

Astra 的 `astra-plan.md` 方向正确，但**授权层过度工程**：它把“基线变更时的一次性审批”实现成了“每次用锚点都重新验证 grant 的生命周期”，并给每条 `approval.capability_ref` 加了逐条绑定。

这条授权层在 r1/r2/r3 连续产生 4 条 P1（都是同一层的绕过或误拒），并且存在**把已注册基线变成永久红门**的阻塞风险。按操作员“阻塞风险最低”的要求，rev23 收敛为：

- **保留**：ARCH 散文区唯一 marker + 固定基线快照 + 从最新已注册 ARCH 快照取锚 + 基线文件哈希校验 + `grant.recorded` 作为基线变更的 supervisor 一次性授权。
- **删除**：`_check_approval_grants`（复用锚点时重新验证 grant 过期/撤销）、`_approval_refs` 与逐条 `capability_ref == 本次 grant` 绑定、以及“字节变化必须有额度变化”的额外拒绝。
- **语义**：grant 只在**新增或改变基线**并注册时核验；注册完成后，基线是已登记的不可变事实，grant 之后的过期/撤销不追溯已注册版本。撤销只阻止未来的基线变更。这样既堵住“工作区直接抬 `lines`”，又不会因审批到期把仓库锁死。

这不是降低债的安全目标：债要求的是“基线不能由工作区直接改写、审批可核”。锚点保证前者，一次性 grant 保证后者；逐次重验是额外的可用性风险，不是债的要求。

## 2. 过度工程与新增阻塞的具体证据

### 2.1 过期/撤销会追溯判死已注册基线

`_check_approval_grants` 在每次 `check_repository` 选择父锚时运行，按 `now` 检查每个非 `operator@` 审批的 `grant.recorded` 仍有效。后果：

- grant 的 `expires_at` 一到，**所有**后续 `arch check` 都会因为历史基线里的旧审批而红；即使这次检查只是读 rev23/rev24 的已注册内容。
- `grant.revoked` 之后同理。撤销一个历史授权会追溯让已注册基线失效，而修复它需要“新 grant + 新基线 + 新 ARCH revision”，新 grant 又必须绑定旧基线 hash；旧基线已不可改写，形成死结。
- 合法通道被堵：日常基线抬升后，审批到期即全仓红；回滚/重放也受同一层影响。

这是**新的阻塞可能**，不是“真正堵住”。债的威胁模型是“候选在同一次改动里抬 `lines`”，不是“已注册事实在审批到期后自动失效”。

### 2.2 逐条 `capability_ref` 绑定误伤合法回滚/混合审批

r2 的 P2 已经证明：合法回滚恢复历史 `operator@...` 或历史 `grant.recorded#` 审批时，`_authorize` 要求历史 ref 等于本次回滚 grant 的新 seq，导致历史文件里的旧 ref 被误拒。r2 的 P1 又证明 bootstrap 可以借“同 ARCH 下任意有效旧 grant”绕过逐条绑定。为了同时堵这个绕过和修误拒，r3 又加了“首次绑定 + 历史豁免”两套分支，复杂度继续上升。

根因不是某个分支写错，而是**把 ref 当成授权事实**：ref 只是审计文本，真正的授权事实是 `grant.recorded.reason` 里绑定的 parent hash / target hash / path / changes。只要 grant 的 reason 与基线 diff 严格一致，ref 是否逐条相等不影响安全性。

### 2.3 bootstrap 特例与“必须有额度变化”

- r2 P1：bootstrap 跳过逐条绑定，`_check_approval_grants` 又接受任意旧 grant，导致“撤销真正 bootstrap grant、引用更早有效 grant 仍放行”。这是一次性语义缺失造成的，不是锚点问题。
- `_authorize` 里“字节变了但没有额度变化就拒”会拒掉合法的同额度重钉（例如只规范化固定基线字节）。债只关心额度上调；这个额外拒绝没有安全收益，只是多一条合法通道被封。

### 2.4 复杂度的可复核信号

- r1：1 条 P1（复用不重验）+ 4 条 P2。
- r2：1 条 P1（bootstrap 绑旧 grant）+ 2 条 P2（锁窗口、回滚误拒）。
- r3：1 条 P1（旧审批豁免可复用）+ 1 条 P2（文档自相矛盾）。

三轮 P1 全部落在 grant 生命周期/ref 绑定这一层；锚点、marker、快照、固定基线本身没有被判绕过。按“最小改动、最少新门”的原则，应收掉这一层，而不是继续加分支。

## 3. 保留部分的边界（仍然真正堵住）

1. `arch check` / `arch register` 只从**已验证账本的最新已注册 ARCH 快照**取锚；工作区 ARCH 草稿不能当锚。
2. 已注册 rev23+ 必须有唯一、规范、路径在 `arch/ratchet-baselines/ARCH-0001.revN.json`、sha256 与文件字节一致的 marker；缺失/重复/越界/大写 hash 都拒。
3. 工作区 `arch/ratchet.json` 的字节必须等于 marker 指向的固定基线；否则 `E_ARCH_RATCHET`。
4. 任何新增/改变基线（包括同额度重钉）必须有一条 supervisor 的 `grant.recorded`，其 `reason` 是 canonical JSON，绑定 `path`、`sha256`、`parent_sha256`、`changes`、ARCH revision，且 `seq` 在父注册事件之后；注册时检查过期与撤销。
5. 注册后基线文件与 ARCH 快照不可改写；同 revision 同内容幂等，不同内容拒绝。
6. 不升 `codist/arch@5`，不改 ledger schema，不改 `arch.registered` / `grant.recorded` 的 payload 形状。

## 4. 合法通道（收敛后应全部可用）

| 场景 | 收敛后行为 |
|---|---|
| 首次 rev23 建锚，bootstrap grant 已存在 | 注册通过，旧 4 条 warning 不变 |
| 已注册基线复用（rev24/25 同 marker） | 通过；grant 之后过期/撤销不影响 |
| 新增额度，grant 绑定 parent/new/changes | 通过；只允许到新上限 |
| 回滚到历史基线，带本次回滚 grant | 通过；历史 approval ref 只作审计，不再要求等于本次 seq |
| 同额度重钉（字节变化、changes 为空） | 有本次 grant 即通过 |
| 无 grant 抬 `lines` | `E_ARCH_RATCHET_GROWTH` |
| 改工作区 ratchet、不改 marker | `E_ARCH_RATCHET`（hash 不符） |
| 删固定基线重建 | `E_ARCH_RATCHET` / rebuild 失败 |
| 注册后撤销 grant | 已注册事实不变；新变更无有效 grant 才拒 |
| 锁窗口内 grant 过期/撤销（新变更） | 锁内复核拒绝，回执不带旧 warning |

## 5. 风险与取舍

- **被评审认为“撤销不追溯”是安全回退**：本裁定明确把它定义为注册时授权语义；撤销是对未来变更的能力回收，不是对已登记事实的撤回。已注册 ARCH 只能通过新 revision 回滚，不能靠撤销 grant 篡改历史。这一点会写进 rev23 正文与测试。
- **ref 不再校验**：`approval.capability_ref` 保留为审计文本，不再是授权事实；伪造 ref 不能抬额度，因为额度变化必须由 grant 的 canonical reason 覆盖。测试要证明“伪造 ref + 无 grant 仍拒”。
- **代码修改范围**：只动 `arch_ratchet.py`、`tests/test_arch_ratchet_anchor.py`、rev23 草稿两处说明；不动 `arch_register.py` 主流程、不动 schema/ledger、不动真实 ARCH/账本。

## 6. 验收

- `arch_ratchet.py` 删除 `_check_approval_grants` / `_approval_refs` / ref 逐条绑定 / 额度变化强制；保留锚点、marker、固定基线、一次性 grant 核验。
- 定向测试覆盖上表 10 个场景；原“注册后过期/撤销必须拒”的断言改为“已注册事实不变，新变更才拒”。
- rev23 草稿 `arch check` 退出 0，仍为 4 条 `W_ARCH_RATCHET_APPROVED` + 1 条预算 warning。
- 全量套件与五道门由督导在注册后复核。

## 7. 与债的关系

`docs/TODO.md:977-982` 的修法方向是“绑不可变锚，或任何 `lines` 上调都必须带 `approval.capability_ref`；两者都要动 schema”。本方案选“不可变锚 + 一次性 supervisor grant”，不升 schema；比 Astra 原案少一整层生命周期重验，满足债的原始威胁模型，且不新增“审批到期锁死仓库”的通道阻塞。

PLAN: done
