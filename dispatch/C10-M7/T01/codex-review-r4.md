**r4 复审通过，P1-2 已关闭。**

1. `requested_payload` 仅允许 `worker_type`、`artifact_kind`、`stage`、`worker_md`、`config_digest`。出现其他键即抛出 `DispatchError("invalid_input", ...)`。`request` 在调用 `ledger.append` 前完成校验，`dispatch_id` 和 `kind` 始终取自 `spec`。[白名单校验](F:/codist/src/codist/dispatch.py:205) · [写入入口](F:/codist/src/codist/dispatch.py:359)
2. 回归用例经真实 `request` 逐一提交十个禁用键，包括 `dispatch_id` 和 `kind`。每次拒绝后都断言临时账本字节与原样一致，最后校验账本仍只有最初的一条事件。[拒绝用例](F:/codist/tests/test_worker_contract.py:629)
3. 对照旧实现，省略 `fields` 时只多一次空字典合并。基础字段的值和键序、指纹输入及 `fingerprint` 的末位位置均保持一致，因此相同 `spec` 生成相同的 payload 字节。[载荷构造](F:/codist/src/codist/dispatch.py:205)
4. r3 的 P1-1 仍检查缺失配置的具体路径，P2 仍在第二次派发后重读第一次的提示词字节并复算 SHA-256。对照 `HEAD`，测试文件仅有追加，旧断言无修改。[P1-1](F:/codist/tests/test_worker_contract.py:465) · [P2](F:/codist/tests/test_worker_contract.py:584)

本次仅做静态复核，未运行套件。工作区只读，结论未写入 `dispatch/C10-M7/T01/codex-review-r4.md`。

REVIEW: pass