# DRW-0049 / T04 第五轮：堵两条越权路径，并把 `remaining` 说清（rev15）

独立评审（`dispatch/DRW-0049/T04/astra-r5.md`，P0=0）判 rev14 **暂不受理**。除 P0 外全部照准，你这一轮就按它修。

## 三条必修（评审原文口径）

**P1-a 同一模块能连续换层。** `src/codist/ratchet_inputs.py:229` 的映射只从正式快照算，不累计已接受的 `arch.module.provisional`。所以在 rev56 真实快照下，同一新模块 `domain → io` 连提交两次，追加前校验和回读都放行——违反 AC-210/c5「借临时映射新增层或换层必须拒绝」。

**P1-b 重放旧注册能绕过正式模块保护。** `src/codist/ledger_store.py:27` 与 `src/codist/ratchet_inputs.py:125` 都取**最后一条** `arch.registered`，而不是**截至该事件生效**的版本。真实 `rev53 → rev56 → 重复 rev53` 下，棘轮锚仍是 rev56，但两条路径都允许把 rev56 已登记为 `service` 的 `arch_headroom` 临时挂到 `io`（旧快照的两个哈希都是真的）。

**P2 `remaining` 不是余额。** `src/codist/arch.py:85` 只传行限与实测行数，超限文件一律报 `floor(limit/2)`。实仓 `ledger_core` 实测 1070、有效分配 `to=1070`，CLI 却报 `remaining: 200` 而不是 0。

## 裁定：纯规则下沉 domain（第四次用这条模板）

1. `src/codist/ledger_core.py`（**已有额度 1070→1170，seq 1471**，够用）新增两条**纯函数**（无 I/O、无事件写入）：
   - 生效注册版本：按 seq 取**最大 revision**的 `arch.registered`；**同版本两条不同 payload 一律拒**；重复出现旧版本不得降版（按 max revision 天然成立，但要用反例钉死）。
   - 同一注册版本内**累计**的临时映射：从该注册事件之后（含跨段）逐条投影 `arch.module.provisional`，得到 `module → layer`；**同一模块第二次映射（哪怕同一层）一律拒**。
2. `src/codist/ledger_store.py`（追加，持锁内）与 `src/codist/ratchet_inputs.py`（回读）**都调这两条纯函数**，再把"正式映射 + 临时映射"合并后交给**现成的** `provisional_layer_violations`。不要各写一份投影。
3. `src/codist/arch.py` 的 headroom：`remaining` = 按**有效分配回放**算（无有效分配 → 0；分配用尽 → 0），另加 `default_remaining` = 常设 +50% 规则下仍可申请的额度（现在是 200）。分配回放复用 `arch_headroom.pick_allocation`，锚点取 `arch/ratchet.json`；158 个文件要**一次事件读取、按文件分组**，别为每个文件重扫 14k 条事件（整条命令要在 60 秒内跑完）。

## 还要做

4. `tests/test_m10_provisional.py` 补/改：
   - `test_headroom_rejects_malformed_arch_section`：`.codist/agents.json` 的 `arch` 段形状非法时，`arch headroom` 退出 2、finding 文案里带 `E_TYPE_MISMATCH`，不退回 400 继续算。
   - 两条越权路径各一个反例：同一模块连续换层被拒（`E_LEDGER_SCHEMA`）；重复旧注册不得降版（rev56 已登记为 `service` 的模块挂 `io` 被拒）。
   - `test_headroom_matches_splitlines` 按新字段改断言（`remaining` / `default_remaining` 两个字段都要断言）。
   - 保留既有三条反例与"薄委派不是第二份实现"的断言。
5. `tests/test_arch_schema_versions.py` 的注释还在说「44 → 45」，断言已是 46——**注释在说谎比断言错更难发现**，改成 T01 加 `ratchet.allocated`（44→45）、T04 加 `arch.module.provisional`（45→46），并写明"本文件锁数量与点名，历史差集锁全名"，不要暗示单个文件锁全部 46 个名字。

## 写集（rev15，未变）

`src/codist/arch.py`、`src/codist/arch_headroom.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`、`src/codist/ledger_store.py`、`src/codist/ratchet_inputs.py`、`tests/test_m10_provisional.py`、`tests/test_event_payload_shapes.py`、`tests/test_arch_schema_versions.py`、`tests/test_ledger_core_closure.py`、`dispatch/DRW-0049/T04/**`。

行数额度（超了就停下报数，不要挤）：`ledger_core` **1070/1170**（新增 100 行可用）、`ledger_shapes` 580/**580 已满**、`arch` 169/400、`arch_headroom` 191/400、`ledger_store` 410/545、`ratchet_inputs` 327/400。

**不改**：层白名单、`arch_ratchet.py`、`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/**`、AC-210 的用例名与数量、`E_CAPABILITY` 的权限语义（层拒绝是 `E_LEDGER_SCHEMA`）。

## 证据（每条真跑，退出码如实写）

```
py -X utf8 -m unittest tests.test_m10_provisional
py -X utf8 -m unittest tests.test_event_payload_shapes
py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config
py -X utf8 -m unittest tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m unittest tests.test_ledger_read tests.test_ledger_split tests.test_ledger_recover tests.test_ledger_head
py -X utf8 -m codist.arch headroom --json
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
git diff --check
```

## 回执

`dispatch/DRW-0049/T04/report-r5.md`（首行 `STATUS: done`；有未完成项写 `blocked.md`）。逐条写：三条 P1/P2 怎么修的、两条反例各自断言了什么、headroom 两个字段在实仓的实测值。

不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
