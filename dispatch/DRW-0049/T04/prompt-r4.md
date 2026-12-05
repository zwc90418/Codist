# DRW-0049 / T04 第四轮：两条阻塞已由督导清掉，只差把闭集断言改对

第三轮的两条停工理由都成立，而且都不是你的代码问题；这两条已经由督导处理完，rev14 已登记并激活（`task.activated` 1469、`drawing.activated` 1470）。

## 已解决（不要重复申请）

1. **ARCH 增长门禁**：ARCH **rev56** 已注册（seq 1467），只把棘轮基线结算到实测（`ledger_core` 1039→1070、`ledger_shapes` 578→580、`ledger_store` 520→410），`arch check` 现在是 **exit 0 / findings 空**，只有既有的 `W_ARCH_BUDGET_UNCALIBRATED` 警告。你不需要再动分配，也不要碰 `arch/**`。
2. **两条闭集断言**：rev14 把 `tests/test_arch_schema_versions.py`、`tests/test_ledger_core_closure.py` 加进 T04 写集。按 T01 当初为 `ratchet.allocated` 做的同一模式改：
   - `tests/test_arch_schema_versions.py`：闭集类数 **45 → 46**，`arch.module.provisional` 显式点名（保留逐类枚举，不许改成 `>=` 或 `in`）。
   - `tests/test_ledger_core_closure.py`：历史集合扣除清单补 `arch.module.provisional`，恢复与历史集合的等值断言。

## 本轮要做的其余事

3. 保留 rev13 的全部实现：`ledger_core.provisional_layer_violations` 为唯一判定，`ledger_store`（追加）与 `ratchet_inputs`（回读）直调 domain，`arch_headroom.validate_provisional_layer` 只做薄委派；委派一致性断言保留。
4. **不许改**：层白名单、`arch_ratchet.py`、`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/**`、T01/T02 已受理写集的语义、AC-210 的用例名与数量。

## 写集（rev14）

`src/codist/arch.py`、`src/codist/arch_headroom.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`、`src/codist/ledger_store.py`、`src/codist/ratchet_inputs.py`、`tests/test_m10_provisional.py`、`tests/test_event_payload_shapes.py`、`tests/test_arch_schema_versions.py`、`tests/test_ledger_core_closure.py`、`dispatch/DRW-0049/T04/**`。

额度（硬上限，超了就停下报数，不要挤：`ledger_shapes` 580/**580** 已满、`ledger_core` 1070/**1070** 已满）：`arch` 169/400、`arch_headroom` 191/400、`ledger_store` 410/545、`ratchet_inputs` 327/400。

## 证据（每条都要真跑，退出码如实写）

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

最后两条要求：`arch check` **exit 0**、`arch headroom` 的逐文件行数与实际 `splitlines()` 一致。

回执 `dispatch/DRW-0049/T04/report-r4.md`（首行 `STATUS: done`；有未完成项才写 `blocked.md`）。不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
