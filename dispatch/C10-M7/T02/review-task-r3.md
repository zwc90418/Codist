# C10-M7 · DRW-0020/T02 r3 复审

只复核 r2 的 2 条：

1. P1：`worker_runtime.check_axes` / `dispatch.once` 是否复用 `worker_config.write_authority`，不匹配组合在 runner 前拒、runner 0 次、无 started；
2. P2：`once` 是否在取得有效 dispatch_id 后先判发起角色，operator + 两制品先得 `E_CAPABILITY` + `capability.denied`，可信督导同夹具才得 `E_DISPATCH_MULTI_ARTIFACT`；
3. 旧 CLI 迁移、Stage 拒绝面、可信 API 成功路径未被削弱。

读 `worker_runtime.py`、`dispatch.py`、`tests/test_worker_contract.py`、`tests/test_dispatch_events.py`、T02 receipt。只读、不跑套件、不改文件。结论落 `dispatch/C10-M7/T02/codex-review-r3.md`，最后 `REVIEW: pass|block`。
