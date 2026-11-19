# 评审任务：C8-A「三处门比合同硬」的接线修正（r1）

你是独立评审。只读，不写文件，**不跑测试套件**（会挂死；需要复现时用 `python -m unittest <单个模块>` 或读代码给出推理）。仓库 `F:\codist`，查 `git diff` 可看全部改动。

## 背景

操作员 2026-11-19 裁定：

> 「真债真修，32+4 改错，46 条规模债豁免……增长仍拒是对的，但现有超规模的不要再视为违反规则要求即可。」

改前三处问题（督导查证）：

1. 46 条既有文件超 400 行，全部 `due: 20`；ARCH rev21 一注册就全部到期阻塞注册。R1 原文「冻结现状基线；新增或恶化阻断，存量按 ratchet 逐步减少；……禁止把全仓立即拆分当作恢复前置条件」；`ARCH-0001.md` §3 第 372 行写的是「到期未还时该图/ARCH 注册**要说明**，不得静默续期」。
2. `arch/clock-allowlist.json` 12 条里 4 条是**写事件/记录时间戳**（`ledger_store.py:26/32`、`prd.py:641`、`dsh_bridge.py:81`），不是检查判据，却按「限期债」登记。
3. `arch_register._review_scope` 只算「本版新增的组件 REQ」，于是改 `layers`/`modules` 的版本范围恒为空 → 被「空范围不算覆盖」拒。ARCH §3 明写允许 `service → domain / io`，而机器块 `service.depends_on` 只写了 `["domain"]`，修它却注册不进去。

## 本轮改动（`git diff`）

| 文件 | 改动 |
|---|---|
| `src/codist/arch_review.py` | 删 `E_ARCH_RATCHET_OVERDUE`；保留 `E_ARCH_RATCHET_GROWTH`、`W_ARCH_RATCHET_APPROVED` |
| `src/codist/arch_ratchet.py` | 基线条目不再要求 `due`；保留 `lines > 400` 与 `E_ARCH_RATCHET_NEW` |
| `arch/ratchet.json` | 46 条删 `due`，其余不动 |
| `src/codist/arch_clock.py` | 条目 `due` 可选：有 `due` 照旧过期；无 `due` 为永久例外 |
| `arch/clock-allowlist.json` | 4 条写时间戳改为永久（删 `due`），8 条真债原样 |
| `src/codist/arch_register.py` | `_review_scope` = 新增组件 REQ ∪（`layers`/`modules` 变化 → `REQ-94`）；空范围诊断点名原因 |
| `tests/*` | 期望同步；新增：永久条目、范围映射、空范围诊断、层变更需覆盖 REQ-94 |

## 请重点攻击（每条都要给「能/不能通过」的结论 + 证据）

1. **永久时钟例外是不是后门**：`due` 可省略后，任何判定读钟都能登记成永久例外而绕开 R22 确定性要求。现有机制有没有阻挡？如果没有，最小收紧方案是什么（不得把 4 条写时间戳误伤）？
2. **评审范围加 `REQ-94` 是否回退了 C7 已修的洞**：构造「删除一个组件 + 把它的模块重分配 + 评审只覆盖 `REQ-94`」的版本，注册门会不会放行？被删组件的 REQ 变成无人认领（`W_ARCH_REQ_UNCOVERED` 只是 warning）算不算缺陷？
3. **棘轮**：删掉到期判据后，是否还有任何路径让「存量规模债」重新变成阻塞，或让「增长」悄悄通过（含 `approval` 上限、新文件、被删文件、`lines` 与实际不符）？
4. **测试是否被削弱**：`tests/test_review_record_gate.py` 里原 `test_t5_empty_artifact_scope_is_refused` 与 `PinOnlyRegistrationTest` 的期望被改，改的是行为还是把断言放松了？`tests/test_arch_progression.py` 删掉 `E_ARCH_RATCHET_OVERDUE` 是否掩盖了残留引用？

## 输出格式

```
## P0|P1|P2|P3-N：一句话
- 证据：文件:行 / 命令 / 复现步骤
- 为什么是问题：…
- 建议改法（最小）：…
```
最后给一行结论：`REVIEW: pass` 或 `REVIEW: blocked`（P0/P1 非空即 blocked）。不要复述改动摘要，只给问题。
