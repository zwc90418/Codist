# DRW-0049 / T01 第六轮：按独立调查的判据集补最后两条

独立调查 `dispatch/DRW-0049/investigation-r1.md` 读完，结论我采纳：**保留逐文件分配，批准时锁事实、消费时只判"这笔额度是否仍有效且覆盖本次增长"**。你 r5 的修补方向与它一致，这一轮只补它指出的**我漏掉的一条**，并收紧 `limit` 的可信边界。

## 必补 1：特批必须绑定"操作员批准的分配意图"，不能只是一张通行证

调查给的反例（必读）：`A.py`、`B.py` 同属 M10A、都 400 行、行限 400；操作员只批 **A 到 700**。督导先用这张特批给 **B 到 700**，然后不再使用。`700 > 400+200` 需要特批，`700 ≤ 400+400` 未破硬顶，授权在先、实测正确、未过期、只用一次、锚与里程碑都匹配——**即使 `grant_seq` 只允许一次，B 仍会被错误放行**。

改法：把 `single_grant` 从布尔改成**意图对象**：

```json
"scope": {"kind": "ratchet_headroom@1", "milestone": "M10A",
          "single_grant": {"file": "src/codist/agents_config.py", "to": 700}}
```

- `single_grant` 出现时必须是对象，**恰好**两键 `file`（`src/codist/<module>.py`）与 `to`（正整数），不接受布尔；
- 分配要吃掉这条特批，必须 `payload.file == single_grant.file` 且 `payload.to == single_grant.to`；
- 唯一性照旧：同一授权只能被一笔分配消费，且该笔必须匹配意图；
- 未匹配的分配**既不授予额度，也不占用**这条特批（后面匹配的分配仍可用）。

兼容：历史事件里若出现布尔 `single_grant`，按"无意图的特批"处理——**不授予任何超额额度**（fail-closed），并在回执里写明这是对历史形状的降级处理。

## 必补 2：`limit` 不能被写大

`ratchet.allocated` 里的 `limit` 是写入方自报的。回放时上限要用 `min(payload.limit, 当前生效行限)`，不能只用 `payload.limit`；否则写一笔 `limit=100000` 就把额度放大。补一条用例：`payload.limit=100000`、当前行限 400、`from=400, to=1200` → 拒。

## 其余不动

r5 的第 1–7 条（`single_grant` 唯一绑定、`basis=min(from,measured)`、追加端时间序、事件记 `limit`、锚点覆盖但不放过刻意收紧、公开判据对齐、收口即失效）保持现状并通过。

## 判据集（调查给的六条，作为本任务的自检清单，回执里逐条打勾）

1. 验身份与前序：角色、文件、类型、授权种类、ARCH 身份；`grant.seq < allocation.seq`；`grant.at ≤ allocation.at ≤ now`；批准时授权未到期未撤销，所属里程碑未收口。
2. 验批准依据：`S ≤ A`（实测不得高于锚点）；后续配置或同名文件的新快照不能重算这笔批准。
3. 验金额与特批：`S < to`；普通上限 `max(S,L) + floor(L/2)`；超它必须匹配意图且 `to ≤ max(S,L) + L`；锁内按 `grant_seq` 唯一占用。
4. 验归属与生命周期：范围容纳 `M`；到期、撤销、收口按注入时刻求值。
5. 验实际覆盖：同文件同结算期按 `seq` 取最新**成立且仍有效**的决定；坏记录跳过，有效但更窄的不跳过；只有 `S ≤ A < measured ≤ to` 才消除该条增长 finding。
6. 验债与结算：每次用额可追溯到以该分配为键的拆分债（owner + 到期里程碑），同笔重放不重复记债。**这一条 r6 不实现**，只要求你在回执里写清现状与缺口（债的登记属于收口面，不是本次施工面）。

## 写集与额度（同 rev3）

`arch_headroom`、`ledger_core`、`ledger_shapes`、`arch_ratchet`、`ledger_store`、四个测试文件、`dispatch/DRW-0049/T01/**`。
上限：`arch_headroom ≤400`、`ledger_core ≤1040`、`ledger_shapes ≤580`、`ledger_store ≤520`、`arch_ratchet ≤400`。
**`tests/test_m10_grant.py` 一行都不许改**（已受理任务证据）。

## 证据（四组全绿）

```
py -X utf8 -m unittest tests.test_m10_ratchet_engine
py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

回执覆盖 `dispatch/DRW-0049/T01/report-r6.md`：六条判据逐条打勾 + 布尔 `single_grant` 的降级处理 + 第 6 条的缺口说明。不要写账本、不要改 `arch/`、不要跑 `scripts/review.py`、不要开宿主 Goal。
