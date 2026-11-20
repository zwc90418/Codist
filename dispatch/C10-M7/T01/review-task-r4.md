# C10-M7 · DRW-0020/T01 r4 复审

astra r3 只剩 P1-2：`dispatch.request(fields=...)` 允许覆盖 `dispatch_id`/`kind`。r4 已加白名单。

请只复核：

1. `dispatch.requested_payload` / `request` 是否只允许五个可选键（`worker_type` / `artifact_kind` / `stage` / `worker_md` / `config_digest`），任何其他键在写事件前抛 `DispatchError("invalid_input", ...)`；
2. 拒绝时临时账本无新增事件；`dispatch_id` 不能被 fields 覆盖；
3. 省略 fields 时旧 payload 字节/键序/指纹输入不变；
4. r3 已确认的 P1-1/P2 未回退；没有改旧测试断言。

读 `src/codist/dispatch.py`、`tests/test_worker_contract.py`、`receipt.md` r4 段。只读、不跑套件、不改文件。结论落 `dispatch/C10-M7/T01/codex-review-r4.md`，最后 `REVIEW: pass|block`。
