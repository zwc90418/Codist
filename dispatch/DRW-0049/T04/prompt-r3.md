# DRW-0049 / T04 第三轮：纯规则下沉 domain，`arch_headroom` 只做薄委派

你的第二次停工也判断对了，而且探针做得干净：两次注入都 `E_ARCH_LAYER_IMPORT` 退出 2，并静态确认两条环。layering 不是靠"改白名单"能解决的。

## 裁定（与 T02 同一条模板）

1. **纯规则放 `ledger_core`（domain）**：新增纯函数（无 I/O、无事件写入），判定"这个 module 能不能挂到这个 layer"：

   ```python
   def provisional_layer_violations(module, layer, *, layers, module_layers) -> list[str]
   ```

   规则不变：`layer` 必须在 `layers` 内；`module` 不得已在 `module_layers` 里；返回空列表表示放行，非空表示拒绝（文案要给得出"为什么"）。

2. **两处必经面直接调 domain**：`ledger_store`（追加、持锁、落盘前）与 `ratchet_inputs.VerifiedLedgerReader`（回读）都调它——io → domain 合法，环断掉。

3. **`arch_headroom.validate_provisional_layer` 改成薄委派**（rev13 已把这个文件给你）：签名与错误语义不变，内部调 `ledger_core.provisional_layer_violations`。额度算术与回放判据一行不动。

4. **不改层白名单、不改 ARCH**。持锁验快照、按事件顺序回放、闭集登记与 `GOOD` 正例仍按 rev12。

## 写集（rev13）

`src/codist/arch.py`、`src/codist/arch_headroom.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`、`src/codist/ledger_store.py`、`src/codist/ratchet_inputs.py`、`tests/test_m10_provisional.py`、`tests/test_event_payload_shapes.py`、`dispatch/DRW-0049/T04/**`。

禁止：`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/**`、`arch_ratchet.py`、其他源码、Git 写操作。

额度：`ledger_core` 1046→1070（seq 1459）、`ledger_store` 396→545（seq 1458）、`ratchet_inputs` 295/400、`arch_headroom` 189/400、`ledger_shapes` 578/**580**（只剩 2 行，不够就先报数）。

## 证据

```
py -X utf8 -m unittest tests.test_m10_provisional
py -X utf8 -m unittest tests.test_event_payload_shapes
py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config
py -X utf8 -m unittest tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m codist.arch headroom --json
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

三条反例断言保留（未知层、已在 ARCH 的模块、绕过追加的坏事件在回读被拒），并**再补一条**：`arch_headroom.validate_provisional_layer` 与 `ledger_core.provisional_layer_violations` 对同一输入给出同一结论（薄委派不是第二份实现）。

回执 `dispatch/DRW-0049/T04/report-r3.md`。不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
