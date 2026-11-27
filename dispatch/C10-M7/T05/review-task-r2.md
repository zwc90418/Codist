# C10-M7 · DRW-0020/T05 r2 复审

只复核 r1 的 2 条：

1. P1：`append_worker_event` 是否在真实账本边界先判 `require_role`，拒绝时自己写 `capability.denied`，测试只回读账本（不是测试代写）；非 current/改报告拒绝也走同一路径。
2. P2：`doctor --skills` 是否比对真实 `worker_events` 权限表；缺一类负例是否 `E_DOCTOR_MISSING`。
3. 原有四类权限、自评审、报告哈希、waive 边界未回退。

读 `worker_runtime.py`、`worker_config.py`、`doctor.py`、`tests/test_worker_contract.py`、T05 receipt/run。只读、不跑套件、不改文件。结论 `dispatch/C10-M7/T05/codex-review-r2.md`，最后 `REVIEW: pass|block`。
