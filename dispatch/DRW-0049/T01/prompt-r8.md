# DRW-0049 / T01 第八轮：`measured_from` 的写读不对称（r7 引入的真缺陷）

## 事实

我按 r7 的口径记了 8 笔真实额度（seq 1418–1421、1424–1427），全部带 `measured_from`（账本自己写的）。随后跑真实流水校验：

```
ERROR: test_all_real_events_pass_the_shape_table_one_by_one (seq=1418/1419/1420/1421, event_type='ratchet.allocated')
PayloadSchemaError: ratchet.allocated payload 形状不合（E_PAYLOAD_SCHEMA）：
  measured_from is a nonnegative line count written only by the ledger
```

**写进去的字段，读的时候被形状表拒了**——账本里已经有 8 条读不出来的真实事件。这是 r7 的写读不对称，必须修，且**不能靠改账本**（append-only）。

## 要做什么

1. **形状表接受 `measured_from`**：`ledger_shapes` 的 `ratchet.allocated` 形状把它作为**可选的非负整数**字段纳入合法集（真实事件已经带它）。
2. **但外部仍不能自报**：`prepare_append_payload` 必须**覆盖**调用方传入的值（现在是 `payload | {measured_from: measured}`，保持），并在测试里证明——传 `measured_from=1` 进去，落盘后是实测值，不是 1。
3. 补两条用例：
   - 带 `measured_from` 的真实流水能通过形状表（这正是我踩的那条）；
   - 外部自报 `measured_from` 被覆盖，不被信任。
4. 不要再改别的字段与语义；`from == 实测`、`limit`、意图匹配、信封身份、占用口径全部保留。

## 额度（我刚记的，够用）

`ledger_core ≤1052`（现 1039）、`ledger_shapes ≤592`（现 578）、`ledger_store ≤534`（现 520）、`arch_headroom ≤400`（现 191）、`arch_ratchet ≤400`（现 328）。`arch check` 现为 0（`arch_headroom` 已在 ARCH rev55 转正），**不许**把它弄回红。

## 证据（必须包含真实流水那条）

```
py -X utf8 -m unittest tests.test_event_payload_shapes
py -X utf8 -m unittest tests.test_m10_ratchet_engine
py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

第一组必须把 `HistoricalEventsTest.test_all_real_events_pass_the_shape_table_one_by_one` 跑绿（它读真实账本）。

回执 `dispatch/DRW-0049/T01/report-r8.md`。不要写账本、不要改 `arch/`、不要跑 `scripts/review.py`、不要开宿主 Goal。
