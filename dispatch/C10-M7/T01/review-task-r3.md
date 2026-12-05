# C10-M7 · DRW-0020/T01 r3 复审

只复审 r2 的 2 条 P1 + 1 条 P2 是否真修，不重新发散；T01 其余已核实项不再要求重证。

## 要读

- `dispatch/C10-M7/T01/codex-review-r2.md` 的 P1/P2
- `src/codist/worker_config.py` 的 `skill_drift`
- `src/codist/dispatch.py` 的 `requested_payload` / `request`
- `tests/test_worker_contract.py` 的 `Types.test_c4`、`PromptDocs.test_c2`、`_record_request`、新增缺失配置用例
- `dispatch/C10-M7/T01/receipt.md` r3 段

## 判定点

1. P1-1：`skill_drift` 是否在“真实施工根缺 `worker/` 或缺 PRD skill”时报 `E_DOCTOR_MISSING`；旧无 worker 能力夹具是否仍兼容；`check_skills` 是否真跑到这两条。
2. P1-2：`Types.test_c3` / `PromptDocs` 是否经生产 `dispatch.request(..., fields=...)` 写 `dispatch.requested`，而不是测试自己合并后 `ledger.append`；无 fields 时旧形状字节是否不变；fingerprint 是否覆盖新字段。
3. P2：AC-172/c2 是否从旧提示词内联字节重算 sha256，并与旧 payload 的 `worker_md.sha256` 比对；两次哈希是否进收据。
4. 有没有靠改旧测试断言、放宽拒绝面或只测 mock 过关。

## 边界

只读；不跑套件；不改文件；`arch check` 红是督导 rev24 的模块/容量登记，不在本次范围。结论落 `dispatch/C10-M7/T01/codex-review-r3.md`，最后 `REVIEW: pass|block`。
