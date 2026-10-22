结论：completed。

- **p1 #1**：[ledger_core.py:96](../../../../src/codist/ledger_core.py:96) 登记 `system.recovered` 仅允许 validator。[权限测试](../../../../tests/test_ledger_codes.py:36)新增 `test_system_recovered_allows_only_validator`、`test_validator_can_append_system_recovered`、`test_worker_and_system_cannot_append_system_recovered`，覆盖成功追加及 worker/system 的 `E_CAPABILITY`。
- **p1 #2**：[ledger_store.py:271](../../../../src/codist/ledger_store.py:271) 重建全局首 seq，追加时保留 `first_seq=1`，缓存按全局语义校验。修正 seed、旧断言及 tampered HEAD。[回归测试](../../../../tests/test_ledger_split.py:128)：`test_two_rotations_preserve_global_head_and_cache_hit`、`test_segment_local_head_first_seq_is_rebuilt_as_global`。
- **p2 #3**：[ledger_store.py:235](../../../../src/codist/ledger_store.py:235) 排除空 current 后核对最后一个段名，陈旧 HEAD 触发扫描重建。[回归测试](../../../../tests/test_ledger_split.py:161) `test_stale_archived_head_rebuilds_before_last_and_append` 验证 `last()=4`、追加 seq=5、verify 通过。

指定验证的真实退出码如下；PowerShell 使用 `exit $LASTEXITCODE` 原样透传：

1. `python -m unittest discover -s tests -t .` → **0，292 条 OK**。
2. `python -m unittest tests.test_ledger_split tests.test_watermark tests.test_layers tests.test_ledger_read tests.test_ledger_codes tests.test_baseline_gate tests.test_prd_register` → **0，63 条 OK**。
3. `python -m codist.ledger rotate --force --root tests/fixtures/replay` → **0**，空 current 幂等，HEAD/归档字节未变。
4. `python -m codist.ledger verify --full --root tests/fixtures/replay` → **0**。
5. `python -m codist.ledger verify --full --root tests/fixtures/tampered` → **2**，首行：`E_SEGMENT_TAMPERED: archive/segment-000001.jsonl seq=2: 第 2 条事件的 prev_hash 不连续`。
6. `python -m codist.ledger` → **3，E_USAGE**。
7. `python -m codist.ledger verify --bogus` → **3，E_USAGE**。
8. `python -m codist.ledger rotate --force --root tests/fixtures/no-ledger` → **2，E_LEDGER_MISSING**，未创建账本。

基线：**C-00 旧 245 / 当前全量 292**；修复前 286，本轮新增 6 条。`baseline-ids.txt` 保留 245 个唯一 id，基线门禁全部通过。新增回归先红后绿。

改动清单：

- `src/codist/ledger_core.py`
- `src/codist/ledger_store.py`
- `tests/test_ledger_codes.py`
- `tests/test_ledger_split.py`
- `tests/fixtures/tampered/ledger/HEAD.json`
- [dispatch/DRW-0001/T01/r5/worker.md](../../../../dispatch/DRW-0001/T01/r5/worker.md)（回执）

测试产生的夹具 `.lock` 已删除，夹具中无 `.lock` / `.tmp` 残留；事件段内容哈希未变。

未解债务：**p2 #4 留 T03；p3 #6 留后续**。`ledger_store.py` 保持 400 行，Ledger 保持 21 个方法。

T01 repair 回执结束。