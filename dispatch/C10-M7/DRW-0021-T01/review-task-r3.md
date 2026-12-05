# C10-M7 · DRW-0021/T01 r3 复审

只复核 r2 的三条：

1. 默认探针不再恒失败：未注入 probe 时 `local` 可通过、前两组失败第三组成功；
2. `worker_type` 有但配置全缺 → `E_FIELD_MISSING` 拒绝，不写 started/不跑 runner；无 worker_type 旧调用兼容；
3. c3 用 W-01 的 `E_FIELD_OUT_OF_RANGE`，不再 `E_CHANNEL_PRIORITY`；
4. r2 的收据 seam（started 实际组）与 Channels/Receipt 原有断言未回退。

读 `channel_probe.py`、`dispatch.py`、`review_channel.py`、`tests/test_worker_contract.py`、T01 receipt/run。只读、不跑套件、不改文件。结论 `dispatch/DRW-0021/T01/codex-review-r3.md`，最后 `REVIEW: pass|block`。
