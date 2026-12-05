# DRW-0049 / T04 第二轮：校验放在两处必经面，写集已扩

你的停工报告我读了，判断对：只登记闭集、角色和形状不够——未知层能写入并通过回读。rev12 已把三处写集给你。

## 裁定：`arch.module.provisional` 的校验放两处必经面

1. **追加面**（`ledger_store`，持锁、落盘前）：用**持锁内已核验**的 ARCH 快照（事件钉住的 `arch.registered` + 哈希核验）取 `layers` 与既有 `modules`，调用 `arch_headroom.validate_provisional_layer(module, layer, layers=…, module_layers=…)`；未知层、已在 ARCH 的模块一律拒，不落事件。
2. **回读面**（`ratchet_inputs.VerifiedLedgerReader.verified_events`）：同一个语义校验，防止"绕过追加直接改文件"的历史事件被当成合法。
3. **闭集正例**（`tests/test_event_payload_shapes.py`）：`GOOD` 补一条 `arch.module.provisional` 正例，派生断言才不会红。
4. `ledger_shapes` 若对点号段数有命名判据，为这个**精确三段名**留例外，别放宽其它事件。

额度我已经记好：`ledger_core` 1046→1070（seq 1459）、`ledger_store` 396→545（seq 1458）、`ratchet_inputs` 295/400 还有余量。`ledger_shapes` 只有 2 行余量——**不够就先报"要多少、为什么"**，我来记。

## 写集（rev12）

`src/codist/arch.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`、`src/codist/ledger_store.py`、`src/codist/ratchet_inputs.py`、`tests/test_m10_provisional.py`、`tests/test_event_payload_shapes.py`、`dispatch/DRW-0049/T04/**`。

禁止：`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/**`、`arch_ratchet.py`、`arch_headroom.py`（用它公开的函数，别改）、其他源码、Git 写操作。

## 证据（全绿才算交）

```
py -X utf8 -m unittest tests.test_m10_provisional
py -X utf8 -m unittest tests.test_event_payload_shapes
py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config
py -X utf8 -m codist.arch headroom --json
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

外加三条**反例**必须各自有断言：未知层被拒、已在 ARCH 的模块被拒、绕过追加写进文件的坏事件在回读时被拒。

回执 `dispatch/DRW-0049/T04/report-r2.md`。不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
