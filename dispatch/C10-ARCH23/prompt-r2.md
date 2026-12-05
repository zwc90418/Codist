# C10-ARCH23 r2：修 P1 授权生命周期 + 去掉临时模块投影 + 补三处测试

## 0. 背景

外层 astra r1 判 block：

- **P1-1**：已注册基线复用锚点时，`_select_baseline` 直接返回，`check_repository` 只把
  `capability_ref` 交给旧 `check_ratchet`；已注册基线对应的 `grant.recorded` 过期/被撤销后
  仍给 `W_ARCH_RATCHET_APPROVED`，后续同基线注册也放行。
- **P2-1**：`bootstrap_check_block` 对已注册 rev22 投影 `ratchet_inputs`/`arch_ratchet→service`，
  压掉 `E_ARCH_MODULE_UNMAPPED`/`E_ARCH_LAYER_IMPORT_INPUT`；应删除投影，接受 rev22 在 rev23
  注册前的过渡期红。
- **P2-3**：缺“注册成功后 grant 过期/撤销”“只改 capability_ref 不改额度”“父版并发推进后
  旧父提交”的直接测试。
- P2-2（真实 rev23 注册）由督导接续，不在本轮。

## 1. 必改

1. **删除 `bootstrap_check_block`**（`arch_ratchet.py:312-320`）及 `arch_register.check_block`
   对它的调用；`arch_model.check_completeness` / `arch_layers.check_imports` 直接用真实 `block`。
   接受当前 rev22 在 `ratchet_inputs.py` 存在时 `arch check` 报 `E_ARCH_MODULE_UNMAPPED` +
   `E_ARCH_LAYER_IMPORT_INPUT`（预期过渡，rev23 注册后消失）；不要再投影。
2. **授权生命周期**：当使用已注册锚点（`_select_baseline` 走 `anchor` 分支）时，对基线里
   `capability_ref` 形如 `grant.recorded#<seq>` 的 approval，逐项复核：
   - 事件存在、type=`grant.recorded`、seq 合法；
   - `actor.role` 在 `allowed_roles("grant.recorded")`；
   - `object.kind=="arch"`、`id=="ARCH-0001"`、`revision <= 当前基线来源 revision`
     （授权绑定引入该额度的 revision；不要求等于当前候选 revision）；
   - `expires_at` 未过期；
   - 无更高 seq 的 `grant.revoked` 指向它（同 r1 的撤销口径）。
   失败 → `E_ARCH_RATCHET_AUTH_INVALID` / `E_ARCH_RATCHET_GROWTH`（block），不得再给
   `W_ARCH_RATCHET_APPROVED`。**旧 5 条 `operator@...`（非 `grant.recorded#`）继续 grandfather**，
   不因没有事件而拒。
3. **测试**（`tests/test_arch_ratchet_anchor.py` 追加）：
   - 注册成功后让 bootstrap grant 过期/追加撤销 → 同基线再次 `check`/`register` 必须拒；
   - 只改 `approval.capability_ref`（额度不变）→ 因工作区 ratchet 字节与锚 hash 不符而拒；
   - 一个线程/模拟事件推进父版，另一个用旧父事件提交 → 拒绝（`arch register` 锁内重读）；
   - 无投影时，新增未登记模块/越层导入仍报 `E_ARCH_MODULE_UNMAPPED`/`E_ARCH_LAYER_IMPORT_INPUT`。
4. 行数：`arch_ratchet.py` 仍 <400、`arch_register.py` ≤493；`ratchet_inputs.py` <400。

## 2. 验证（`dispatch/C10-ARCH23/run/NN-*.out`，追加）

- 目标测试：`{python} -m unittest tests.test_arch_ratchet_anchor tests.test_arch_review tests.test_arch_register tests.test_arch_snapshot tests.test_arch_v4_gates tests.test_arch_schema_versions tests.test_arch_progression -v` → OK；
- `{python} -m codist.arch check arch/ARCH-0001.md`：此时**预期退 2**，且 findings 恰好是
  `E_ARCH_MODULE_UNMAPPED`（ratchet_inputs）+ `E_ARCH_LAYER_IMPORT_INPUT`（arch_ratchet/或
  sources? 只应有新模块相关）+ 既有 4 warn/1 budget；把完整输出存档，并在 report 里写明
  “rev23 注册后应恢复 0”；
- `{python} -m codist.arch check dispatch/C10-ARCH23/ARCH-0001.rev23.draft.md`：应只剩
  `E_ARCH_RATCHET_GROWTH`（缺 bootstrap grant），无模块/层错误；
- 行数打印、`git diff --stat`。

## 3. 交付

- 更新 `dispatch/C10-ARCH23/report-r2.md`（或追加到 report-r1.md），写清 P1/P2 修复、
  预期过渡红、测试与证据、行数；`STATUS: done|blocked`。
- 不写 Git；不碰真实 ARCH/ledger/docs；bootstrap 与 rev23 由督导做。
